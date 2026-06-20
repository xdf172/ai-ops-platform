"""
AI 服务配置管理
"""
import os
from dotenv import load_dotenv

load_dotenv()

# 模型配置
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2-1.5B-Instruct")
GPU_DEVICE = os.getenv("GPU_DEVICE", "cuda:0")

# API 鉴权
API_KEY = os.getenv("API_KEY", "")

# 服务配置
HOST = "0.0.0.0"
PORT = int(os.getenv("AI_SERVICE_PORT", "8000"))

# 生成参数
MAX_NEW_TOKENS = 512
TEMPERATURE = 0.7
