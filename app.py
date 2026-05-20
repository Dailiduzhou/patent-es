import json
import pathlib
from fastapi import FastAPI, Depends
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import StreamingResponse
import service.elastic as elastic
from service.elastic.countPatentsInfos import CountPatentsInfosResp
from service.elastic.searchById import PatentDetail
from service.llm.llm import llmChatService

app = FastAPI(
    title="科技情报",
    description="科技情报项目的API文档",
    version="1.0.0"
)

# 设置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源（在生产环境中应限制为具体的域名）
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有HTTP方法
    allow_headers=["*"],  # 允许所有HTTP头

)


@app.get("/llmChat")
async def llmChat(prompt: str):
    # 流式返回
    return StreamingResponse(llmChatService(prompt), media_type='text/event-stream')


@app.get("/searchPatents")
def searchPatents(req: elastic.SearchPatentsReq = Depends()):
    """
    搜索专利信息。

    允许用户根据多种条件（如关键词、作者、组织、日期范围、专利类型等）搜索专利信息。
    具体的返回参数建议打印一下看看,写了返回结构体就报错......
    参数:
    - `query`: 关键词模糊搜索
    - `authors`: 作者名称
    - `organizations`: 组织名称
    - `publication_start_date`: 出版起始时间 (格式: yyyyMMdd)
    - `publication_end_date`: 出版截止时间 (格式: yyyyMMdd)
    - `application_start_date`: 申请起始时间 (格式: yyyyMMdd)
    - `application_end_date`: 申请截止时间 (格式: yyyyMMdd)
    - `application_type`: 专利类型
    - `topics`: 专利主题
    - `page`: 页码 (默认值: 1)
    - `size`: 每页结果数 (默认值: 10)

    返回:
    - `total`: 搜索结果总数
    - `items`: 专利信息列表
    """
    print(req)
    resp =elastic.searchPatents(req)
    return resp


@app.get("/getPatentById")
def getPatentById(Id: str) -> PatentDetail:
    """
    通过专利的唯一标识符 (ID) 获取专利详细信息。

    参数:
    - `_id`: 专利的唯一标识符。

    返回:
    - `PatentDetail`: 专利的详细信息，包括标题、编号、作者、摘要、描述等。
    """
    print(Id)
    resp = elastic.search_by_id(Id)
    print(resp)
    return resp


@app.get("/countPatentsInfos")
def countPatentsInfos(req: elastic.CountPatentsInfosReq = Depends()) -> CountPatentsInfosResp:
    """
    统计专利信息的数量和分布情况。

    允许用户根据指定的查询条件（如作者、组织、申请日期、出版日期、专利类型、技术主题等）来统计专利的数量。

    参数:
    - `query`: 关键词模糊搜索
    - `authors`: 作者名称
    - `organizations`: 组织名称
    - `publication_start_date`: 出版起始时间 (格式: yyyyMMdd)
    - `publication_end_date`: 出版截止时间 (格式: yyyyMMdd)
    - `application_start_date`: 申请起始时间 (格式: yyyyMMdd)
    - `application_end_date`: 申请截止时间 (格式: yyyyMMdd)
    - `application_type`: 专利类型
    - `topics`: 专利主题

    返回:
    - `AggregationResult`: 包含专利的年度分布、技术主题分布、申请类型分布和组织分布的统计结果。
    """
    print(req)
    resp = elastic.count_patents_infos(req)
    return  resp



if __name__ == "__main__":
    # 启动
    import uvicorn

    # 获取 OpenAPI 规范
    openapi_schema = app.openapi()

    # 将其保存为 JSON 文件
    output_file = pathlib.Path("openapi.json")
    output_file.write_text(json.dumps(openapi_schema, indent=2))
    uvicorn.run(app, host="0.0.0.0", port=8000)
