# 这里是初始化这个llm模型，这里使用的最新的llama3.1
import json
import re

from langchain_community.chat_models import ChatOllama
from langchain_core.prompts import PromptTemplate

llm = ChatOllama(model="llama3.1")


# 解析函数
def getKeyValue(answer):
    extracted_data = {}
    while True:
        # 获取值的情况一,存在key且value完整
        match = re.search(r'\"(\w+)\":\s*\"(.+?)\"', answer)
        if match:
            key, value = match.groups()
            # 存储键值对到字典
            extracted_data[key] = value
            # 更新 answer，去掉已处理的key和value部分
            answer = answer[match.end():]
            if extracted_data.get('title') and extracted_data.get('content'):
                yield extracted_data, answer
                break
            continue
        break


# 定义一个生成响应的异步生成器
async def llmChatService(prompt: str):
    # 使用模板生成最终的 prompt
    prompt_template = PromptTemplate(
        template="""请根据以下提示生成一个JSON数组响应,不要包含除数组以外的文字。
        每个对象应包含两个部分：title 和 content, 其中应当至少包含三个对象, 自行调整对象数量。
            提示: {prompt}
            返回格式:
            [
                {{
                    "title": "<你的标题>",
                    "content": "<你的内容>"
                }},
                {{
                    "title": "<你的标题>",
                    "content": "<你的内容>"
                }},
                {{
                    "title": "<你的标题>",
                    "content": "<你的内容>"
                }}
            ]
            """,
        input_variables=["prompt"]
    )

    # 初始化存储 LLM 返回内容的变量
    answer = ""
    # 格式化提示
    formatted_prompt = prompt_template.format(prompt=prompt)
    count = 0

    # 从 LLM 获取流式响应这里是一个异步的设计,但是需要处理没能够处理完的answer,应当在这个异步处理结束之后在进行一次处理
    async for completion in llm.astream(formatted_prompt):
        answer += completion.content  # 追加新的内容到 answer
        count += 1
        if count == 20:
            # 清空计数值
            count = 0
            # 调用解析函数并持续返回解析值
            for extracted_data, new_answer in getKeyValue(answer[:]):
                # 持续更新answer防止answer不出现变化
                answer = new_answer
                yield f"data: {json.dumps(extracted_data)}\n\n"
        if answer.endswith('\n    }\n]'):
            for extracted_data, new_answer in getKeyValue(answer[:]):
                answer = new_answer
                # 持续更新answer防止answer不出现变化
                yield f"data: {json.dumps(extracted_data)}\n\n"