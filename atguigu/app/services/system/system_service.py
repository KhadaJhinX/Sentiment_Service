import os
from typing import Any

from dotenv import set_key

from atguigu.engines.contract.settings import ENV_FILE, get_settings, reload_setting

# 定义一个变量来存储所有返回页面需要的变量列表
# 允许的配置键
ALLOWED_CONFIG_KEYS = [
    "DB_HOST",
    "DB_PORT",
    "DB_USER",
    "DB_NAME",
    "INSIGHT_AGENT_API_KEY",
    "INSIGHT_AGENT_BASE_URL",
    "INSIGHT_AGENT_MODEL_NAME",
    "INSIGHT_AGENT_MODEL_PROVIDER",
    "MEDIA_AGENT_API_KEY",
    "MEDIA_AGENT_BASE_URL",
    "MEDIA_AGENT_MODEL_NAME",
    "MEDIA_AGENT_MODEL_PROVIDER",
    "REPORT_ENGINE_API_KEY",
    "REPORT_ENGINE_BASE_URL",
    "REPORT_ENGINE_MODEL_NAME",
    "REPORT_ENGINE_MODEL_PROVIDER",
    "HOST_AGENT_API_KEY",
    "HOST_AGENT_BASE_URL",
    "HOST_AGENT_MODEL_NAME",
    "HOST_AGENT_MODEL_PROVIDER",
    "ANSPIRE_API_KEY",
    "ANSPIRE_BASE_URL",
]


# 只保留后四位数据
def _mask_secret(text: str):
    if text is None:
        return ""
    # 返回脱敏数据
    return f"****{text[-4:]}"


class SystemService:
    # 定义一个函数
    def read_config_info(self) -> dict[str, Any]:
        # 1.获取Settings配置信息
        current_config = get_settings()
        # 声明一个变量
        result: dict[str, Any] = {}
        # current_config.DB_NAME能够读取到数据的名称
        # 2.循环遍历ALLOWED_CONFIG_KEYS
        for key in ALLOWED_CONFIG_KEYS:
            # 1>读取配置文件中的数据DB_HOST=current_config.DB_NAME
            text = getattr(current_config, key, None)
            # 2>要对数据进行脱敏处理
            if key.endswith("_API_KEY"):
                # 数据脱敏：最后四位字符
                text = _mask_secret(text)
            result[key] = text
        # 返回数据
        return result

    # 定义一个函数用于修改配置文件信息：config_info: DB_NAME: "media_crawler12"
    def update_config_info(self, config_info: dict[str, Any]):
        # 本质就是修改对应.env配置文件中的属性，还需要重新加载属性
        # 1.先做一个防御性检查
        unknowns_keys = [
            key for key in config_info.keys() if key not in ALLOWED_CONFIG_KEYS
        ]
        # 2.判断unknowns_keys列表！
        if unknowns_keys:
            raise ValueError(f"Unknown keys: {unknowns_keys}")
        # 3.修改：需要使用一个set_key()函数
        for key, value in config_info.items():
            # quote_mode="never"表示修改成功之后，修的值不会带有引号DB_DIALECT="mysql"
            set_key(ENV_FILE, key, value, quote_mode="never")
            os.environ[key] = value
        # 4.重新加载
        reload_setting()
