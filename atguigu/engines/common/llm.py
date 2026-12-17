import asyncio
from typing import Any, TypeVar

from langchain.chat_models import init_chat_model
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from atguigu.engines.common.retries import with_retry
from atguigu.engines.contract.agent_role import ROLE_INFOS, RoleKey
from atguigu.engines.contract.settings import get_settings

# 定义一个泛型T
T = TypeVar("T")


class LLMClient:
    """LLM客户端封装：统一调用与重试"""

    def __init__(
        self, api_key: str, model_name: str, base_url: str, model_provider: str
    ) -> None:
        self.api_key = api_key
        self.model_name = model_name
        self.base_url = base_url
        self.model_provider = model_provider

    @classmethod
    def from_role(cls, role: RoleKey) -> "LLMClient":
        """
        role:insight==gpt;media==qwen
        llm_client = LLMClient.from_role(role)
        """
        # 1.先读取配置文件数据
        settings = get_settings()
        # 2.根据role角色来判断获取哪个大模型的配置信息
        # role=insight(INSIGHT_AGENT) media(MEDIA_AGENT)
        # prefix=INSIGHT_AGENT或者prefix=MEDIA_AGENT
        config_prefix = ROLE_INFOS[role].config_prefix
        # 3.最终目的是创建LLMClient这个对象并返回
        return cls(
            api_key=getattr(settings, f"{config_prefix}_API_KEY"),
            model_name=getattr(settings, f"{config_prefix}_MODEL_NAME"),
            base_url=getattr(settings, f"{config_prefix}_BASE_URL"),
            model_provider=getattr(settings, f"{config_prefix}_MODEL_PROVIDER"),
        )

    @with_retry
    async def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        """
        利用大模型生成文本数据
        注意提示词模版中不能有变量；如果有变量，必须将这个变量改为具体的文本！
        """
        # 1.获取大模型输入的内容
        message_context: list[BaseMessage] = self.build_message_context(
            system_prompt, user_prompt
        )
        # 2.调用大模型
        chat_model = self.init_chat_object_model()
        # 3.获取模型结果
        final_chunks = []
        try:
            async for chunk in chat_model.astream(message_context):
                # 内容在chunk.content中
                # 接收文本数据：text=chunk.content
                if text := chunk.content:
                    final_chunks.append(text)
        except Exception as e:
            raise ValueError(f"{self.model_name}调用失败，异常信息：{str(exec)}")
        # 返回数据
        return "".join(final_chunks)

    def init_chat_object_model(self, is_structed: bool = False):
        """
        创建模型：llm=init_chat_mode(模型配置)
        主要Kimi模型
        """
        model_name: str = self.model_name.lower()
        # 判断模型是否属于Kimi模型，如果属于Kimi模型则关闭模型的思考模式！
        # 如果是结构化输出，则is_structed=True
        # 什么一个变量
        kwargs: dict[str, Any] = {}
        if is_structed and (model_name in "kimi" or "moonshot" in model_name):
            kwargs["extra_body"] = {"thinking": {"type": "disabled"}}
        return init_chat_model(
            model=self.model_name,
            api_key=self.api_key,
            base_url=self.base_url,
            model_provider=self.model_provider,
            **kwargs,
        )

    def build_message_context(
        self, system_prompt: str, user_prompt: str
    ) -> list[BaseMessage]:
        """
        构建消息
        """
        return [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]

    @with_retry
    async def generate_object(
        self, system_prompt: str, user_prompt: str, structed_object: type[T]
    ) -> T:
        """
        利用大模型生成结构化数据
        """
        # 1.获取大模型输入的内容
        message_context: list[BaseMessage] = self.build_message_context(
            system_prompt, user_prompt
        )
        # 2.调用大模型，生成结构化对象：考虑如何保证结构化对象的稳定性？针对于不同的模型，生成结构化方式有差异：Kimi
        chat_model = self.init_chat_object_model(is_structed=True)
        # 3.获取模型结果，面试题，生成结构化对象时有三种模式：function_calling、json_mode、json_schema
        structed = chat_model.with_structured_output(
            structed_object, method="json_schema"
        )
        # 4.获取结果数据
        try:
            result = await structed.ainvoke(message_context)
            if result is None:
                raise ValueError(f"{system_prompt} is not a structured output")
        except Exception as e:
            raise ValueError(f"{self.model_name}调用失败，异常信息：{str(exec)}")
        # 5.返回数据
        return result


# 测试：
if __name__ == "__main__":
    # 想要测试：generate_text()
    # 1.创建LLMClient对象；
    llm_client = LLMClient.from_role("media")

    # 2.创建一个异步测试函数
    async def text():
        result = await llm_client.generate_text(
            system_prompt="你是一个诗人，能做任何意境的古诗",
            user_prompt="今天下雨了，心情不美丽，给我做一首七言律诗",
        )
        print(result)

    asyncio.run(text())
