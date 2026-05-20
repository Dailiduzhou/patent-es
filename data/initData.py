import json
import pandas as pd
import tqdm
from elasticsearch import Elasticsearch, logger, helpers

ES_HOST_URL = "https://localhost:9200"
ES_USER_NAME = "elastic"
ES_PWD = "123456"
USPTO_PATENT_INDEX_NAME = "properties"
TOPIC_FILE_PATH = "./topic.csv"
class USTPOESClient:
    def __init__(self) -> None:
        # 实例化elastic客户端
        self.es = Elasticsearch(
            ES_HOST_URL,
            basic_auth=(ES_USER_NAME, ES_PWD),
            verify_certs=False,
            ssl_show_warn=False,
        )
        self.topics_mapping = {}

    def create_index(self) -> None:
        """创建索引(建表)"""
        mappings = {
            "properties": {
                "publication_title": {"type": "text"},
                "publication_number": {"type": "keyword"},
                "publication_date": {"type": "date", "format": "yyyyMMdd"},
                "grant_date": {"type": "date", "format": "yyyyMMdd"},
                "application_number": {"type": "keyword"},
                "application_type": {"type": "keyword"},
                "application_date": {"type": "date", "format": "yyyyMMdd"},
                "application_status": {"type": "keyword"},
                "authors": {"type": "keyword"},
                "organizations": {"type": "keyword"},
                "CPC_IPC": {"type": "keyword"},
                "abstract": {"type": "text"},
                "descriptions": {"type": "text"},
                "claims": {"type": "text"},
                "abstract_zh": {"type": "text"},
                "descriptions_zh": {"type": "text"},
                "claims_zh": {"type": "text"},
                "topics": {"type": "keyword"},  # 新增的 topics 字段
            }
        }

        if self.es.indices.exists(index=USPTO_PATENT_INDEX_NAME):
            logger.info(f"The index {USPTO_PATENT_INDEX_NAME} exists.")
        else:
            self.es.indices.create(index=USPTO_PATENT_INDEX_NAME, mappings=mappings)
            logger.info(f"The index {USPTO_PATENT_INDEX_NAME} has been created successfully.")

    def load_topics_mapping(self, filepath):
        """加载CPC/IPC与技术主题之间的映射关系"""
        # 读取 CSV 文件，并处理可能存在的 BOM 字符
        with open(filepath, 'r', encoding='utf-8') as file:
            df = pd.read_csv(file)

        for index, row in df.iterrows():
            # 去除换行符、多余空白，进一步去除技术名称中的多余空格
            technology_name = ' '.join(row['技术名称'].replace(' ','').replace('\n', '').split())
            ipc_codes = str(row['国际专利分类号']).replace('\n', '').strip().split('、')  # 去除换行符、前后空白，并分割

            for code in ipc_codes:
                prefix = code.split('*')[0].strip()  # 获取前缀部分并去除前后空白
                if prefix in self.topics_mapping:
                    self.topics_mapping[prefix].add(technology_name)  # 如果前缀已存在，添加到集合中
                else:
                    self.topics_mapping[prefix] = {technology_name}  # 否则创建新的集合

        # 进一步确保所有内容都已正确清理
        clean_mapping = {}
        for key, value_set in self.topics_mapping.items():
            clean_key = key.replace('\ufeff', '').strip()  # 去除BOM和空白
            clean_value_set = {' '.join(v.replace('\ufeff', '').strip().split()) for v in value_set}  # 清理集合中的值
            clean_mapping[clean_key] = clean_value_set

        self.topics_mapping = clean_mapping  # 更新映射字典为清理后的结果

    def get_topics(self, cpc_ipc_codes):
        """根据CPC/IPC列表返回对应的技术主题"""
        topics = set()
        for code in cpc_ipc_codes:
            for prefix in self.topics_mapping:
                if code.startswith(prefix):
                    topics.update(self.topics_mapping[prefix])
        return list(topics)

    def add_patent_to_index(self, patents):
        """批量将专利保存进ES索引"""
        number_of_patents = len(patents)
        # 加载专利topic映射
        self.load_topics_mapping(TOPIC_FILE_PATH)

        def generate_actions():
            for doc in patents:
                cpc_ipc_codes = doc.get("CPC/IPC", None)
                topics = self.get_topics(cpc_ipc_codes)  # 获取topics

                yield {
                    "publication_title": doc.get("publication_title", None),
                    "publication_number": doc.get("publication_number", None),
                    "publication_date": doc.get("publication_date", None),
                    "grant_date": doc.get("grant_date", None),
                    "application_number": doc.get("application_number", None),
                    "application_type": doc.get("application_type", None),
                    "application_date": doc.get("application_date", None),
                    "application_status": doc.get("application_status", None),
                    "authors": doc.get("authors", None),
                    "organizations": doc.get("organizations", None),
                    "CPC_IPC": cpc_ipc_codes,
                    "abstract": doc.get("abstract",None),
                    "descriptions": doc.get("descriptions",None),
                    "claims": doc.get("claims",None),
                    "abstract_zh": None,
                    "descriptions_zh": None,
                    "claims_zh": None,
                    "topics": topics,  # 添加topics到文档
                }

        logger.info("Indexing documents...")
        progress = tqdm.tqdm(unit="patents", total=number_of_patents)
        successes = 0

        for ok, _ in helpers.streaming_bulk(
                client=self.es,
                index=USPTO_PATENT_INDEX_NAME,
                actions=generate_actions(),
                chunk_size=1,
                raise_on_error=False,
        ):
            progress.update(1)
            successes += ok

        logger.info("Indexed %d/%d documents" % (successes, number_of_patents))

    def delete_index(self) -> None:
        self.es.indices.delete(index=USPTO_PATENT_INDEX_NAME)

    def update_doc(self, doc_id, update_body):
        """更新数据的指定部分"""
        try:
            self.es.update(index=USPTO_PATENT_INDEX_NAME, id=doc_id, body=update_body)
            logger.info(f"Document {doc_id} updated successfully!")
        except Exception as e:
            logger.info(f"Error updating document: {e}")

# 初始化客户端
client=USTPOESClient()
# 读取数据
json_list = []
with open("./btd-5000.jsonl", 'r', encoding='utf-8') as f:
    for line in f:
        # 每一行都是一个JSON对象
        json_obj = json.loads(line.strip())
        json_list.append(json_obj)
# 删除原来的数据表
client.delete_index()
# 创建新的数据表
client.create_index()
# 批量存储数据
client.add_patent_to_index(json_list)
