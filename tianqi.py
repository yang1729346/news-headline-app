from fastapi import FastAPI, Query
import uvicorn

# 初始化 FastAPI，这些描述会被 Dify 读取
app = FastAPI(
    title="本地实时天气插件",
    description="获取国内城市的实时天气情况",
    version="1.0.0"
)

# 定义接口和参数
@app.get("/api/weather", summary="获取指定城市的实时天气")
def get_weather(
    location: str = Query(..., description="想要查询的城市名称，例如：北京、上海")
):
    """
    这里放置你真实的查询代码。
    为了演示，这里直接返回一段模拟数据。
    """
    print(f"收到 Dify 的请求，正在查询: {location}")
    return {
        "location": location,
        "temperature": "22",
        "condition": "晴朗",
        "wind_direction": "东南风"
    }

if __name__ == "__main__":
    # 启动本地服务，监听 8000 端口
    uvicorn.run(app, host="0.0.0.0", port=8000)