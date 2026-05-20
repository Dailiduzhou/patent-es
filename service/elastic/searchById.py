from typing import Optional, List

from elasticsearch import Elasticsearch
from openai import BaseModel

# 全局化配置
ES_HOST_URL = "https://localhost:9200"
ES_USER_NAME = "elastic"
ES_PWD = "123456"
USPTO_PATENT_INDEX_NAME = "properties"


# 响应模型
class PatentDetail(BaseModel):
    publication_title: Optional[str]
    publication_number: Optional[str]
    publication_date: Optional[str]
    grant_date: Optional[str]
    application_number: Optional[str]
    application_type: Optional[str]
    application_date: Optional[str]
    application_status: Optional[str]
    authors: Optional[List[str]]
    organizations: Optional[List[str]]
    cpc_ipc: Optional[List[str]]  # 修改字段名为有效的Python标识符
    abstract: Optional[str]
    descriptions: Optional[str]
    claims: Optional[str]
    abstract_zh: Optional[str]
    descriptions_zh: Optional[str]
    claims_zh: Optional[str]
    topics: Optional[List[str]]


def search_by_id(_id: str):

    es = Elasticsearch(
        ES_HOST_URL,
        basic_auth=(ES_USER_NAME, ES_PWD),
        verify_certs=False,
        ssl_show_warn=False,
    )
    response = es.get(
        index=USPTO_PATENT_INDEX_NAME,
        id=_id
    )
    return PatentDetail(**response['_source'])
