from typing import Optional, Dict
from pydantic import BaseModel
from fastapi import FastAPI, Depends
from elasticsearch import Elasticsearch


# 请求模型
class CountPatentsInfosReq(BaseModel):
    query: Optional[str] = None
    authors: Optional[str] = None
    organizations: Optional[str] = None
    publication_start_date: Optional[str] = None
    publication_end_date: Optional[str] = None
    application_start_date: Optional[str] = None
    application_end_date: Optional[str] = None
    application_type: Optional[str] = None
    topics: Optional[str] = None


# 响应模型
class CountPatentsInfosResp(BaseModel):
    yearly_patents: Dict[str, int]
    topics_count: Dict[str, int]
    application_type_count: Dict[str, int]
    organizations_count: Dict[str, int]


# 全局化配置
ES_HOST_URL = "https://localhost:9200"
ES_USER_NAME = "elastic"
ES_PWD = "123456"
USPTO_PATENT_INDEX_NAME = "properties"


def count_patents_infos(req: CountPatentsInfosReq = Depends()):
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

    if req.organizations:
        must_queries.append({
            "multi_match": {
                "query": req.organizations,
                "fields": ["organizations"]
            }
        })

    if req.authors:
        must_queries.append({
            "multi_match": {
                "query": req.authors,
                "fields": ["authors"]
            }
        })

    if req.application_type:
        must_queries.append({
            "term": {
                "application_type": req.application_type
            }
        })

    if req.topics:
        must_queries.append({
            "terms": {
                "topics": req.topics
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

    aggregations = {
        "yearly_patents": {
            "date_histogram": {
                "field": "publication_date",
                "calendar_interval": "year",
                "format": "yyyy"
            }
        },
        "topics_count": {
            "terms": {
                "field": "topics",
                "size": 10
            }
        },
        "application_type_count": {
            "terms": {
                "field": "application_type",
                "size": 10
            }
        },
        "organizations_count": {
            "terms": {
                "field": "organizations",
                "size": 10
            }
        }
    }

    response = es.search(
        index=USPTO_PATENT_INDEX_NAME,
        query=query,
        aggs=aggregations,
        size=0,
        _source=["publication_title", "application_type", "topics", "publication_date", "organizations"]
    )

    yearly_patents = response['aggregations']['yearly_patents']['buckets']
    topics_count = response['aggregations']['topics_count']['buckets']
    application_type_count = response['aggregations']['application_type_count']['buckets']
    organizations_count = response['aggregations']['organizations_count']['buckets']

    results = {
        "yearly_patents": {bucket['key_as_string']: bucket['doc_count'] for bucket in yearly_patents},
        "topics_count": {bucket['key']: bucket['doc_count'] for bucket in topics_count},
        "application_type_count": {bucket['key']: bucket['doc_count'] for bucket in application_type_count},
        "organizations_count": {bucket['key']: bucket['doc_count'] for bucket in organizations_count},
    }

    return results
