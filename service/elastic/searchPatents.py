from typing import Optional
from pydantic import BaseModel
from elasticsearch import Elasticsearch


class SearchPatentsReq(BaseModel):
    # 模糊查询大意
    query: Optional[str] = None
    # 作者
    authors: Optional[str] = None
    # 组织
    organizations: Optional[str] = None
    # 出版起始时间-截止时间
    publication_start_date: Optional[str] = None
    publication_end_date: Optional[str] = None
    # 专利起始时间-截止时间
    application_start_date: Optional[str] = None
    application_end_date: Optional[str] = None
    # 专利类型
    application_type: Optional[str] = None
    # 专利主题
    topics: Optional[str] = None
    page: Optional[int] = 1
    size: Optional[int] = 10


# 全局化配置
ES_HOST_URL = "https://localhost:9200"
ES_USER_NAME = "elastic"
ES_PWD = "123456"
USPTO_PATENT_INDEX_NAME = "properties"
TOPIC_FILE_PATH = "../../data/topic.csv"


def searchPatents(req: SearchPatentsReq):
    es = Elasticsearch(
        ES_HOST_URL,
        basic_auth=(ES_USER_NAME, ES_PWD),
        verify_certs=False,
        ssl_show_warn=False,
    )
    must_queries = []
    filter_queries = []

    if req.query:
        must_queries.append({
            "multi_match": {
                "query": req.query,
                "fields": ["publication_title", "abstract", "authors", "organizations"]
            }
        })

    if req.organizations != None:
        must_queries.append({
            "multi_match": {
                "query": req.organizations,
                "fields": ["organizations"]
            }
        })

    if req.authors != None:
        must_queries.append({
            "multi_match": {
                "query": req.authors,
                "fields": ["authors"]
            }
        })

    if req.application_type:
        must_queries.append({
            "multi_match": {
                "query": req.application_type,
                "fields": ["application_type"]
            }
        })

    if req.topics:
        must_queries.append({
            "multi_match": {
                "query": req.topics,
                "fields": ["topics"]
            }
        })

    if req.application_start_date or req.application_end_date:
        range_query = {}
        if req.application_start_date:
            range_query["gte"] = req.application_start_date.replace("-", "")
        if req.application_end_date:
            range_query["lte"] = req.application_end_date.replace("-", "")

        filter_queries.append({"range": {"application_date": range_query}})

    if req.publication_start_date or req.publication_end_date:
        range_query = {}
        if req.publication_start_date:
            range_query["gte"] = req.publication_start_date.replace("-", "")
        if req.publication_end_date:
            range_query["lte"] = req.publication_end_date.replace("-", "")

        filter_queries.append({"range": {"publication_date": range_query}})

    query = {
        "bool": {
            "must": must_queries,
            "filter": filter_queries
        }
    }

    response = es.search(
        index=USPTO_PATENT_INDEX_NAME,
        query=query,
        fields=[
            "publication_title",
            "publication_number",
            "authors",
            "abstract",
            "organizations",
            "publication_date",
            "application_date",
            "application_type",
            "section_class_subclass_groups",
        ],
        _source=False,
        from_=(req.page - 1) * req.size,
        size=req.size,
        track_total_hits=True
    )

    hits = response["hits"]["hits"]

    if len(hits) == 0:
        total_hits = 0
    else:
        total_hits = response["hits"]["total"]["value"]
    return {
        "total": total_hits,
        "items": hits
    }
