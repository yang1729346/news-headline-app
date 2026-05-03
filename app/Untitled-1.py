# d:\project\app\api\v1\memory.py
from fastapi import APIRouter
from typing import Optional
from app.agents.person_chef import memory_manager
from app.common.memory_manager import memory_manager as global_memory_manager

router = APIRouter()


@router.get("/contexts")
async def list_memory_contexts():
    """获取所有记忆上下文列表"""
    contexts = global_memory_manager.list_contexts()
    return {"contexts": contexts}


@router.post("/contexts")
async def create_memory_context(context_id: str, name: str, description: str = ""):
    """创建新的记忆上下文"""
    success = global_memory_manager.create_context(context_id, name, description)
    if success:
        return {"success": True, "message": "记忆上下文创建成功"}
    else:
        return {"success": False, "message": "记忆上下文已存在或创建失败"}


@router.delete("/contexts/{context_id}")
async def delete_memory_context(context_id: str):
    """删除记忆上下文"""
    success = global_memory_manager.delete_context(context_id)
    if success:
        return {"success": True, "message": "记忆上下文删除成功"}
    else:
        return {"success": False, "message": "删除记忆上下文失败"}


@router.get("/contents")
async def get_memory_contents(context_id: str, content_type: Optional[str] = None):
    """获取特定记忆上下文的内容"""
    contents = global_memory_manager.get_memory_contents(context_id, content_type)
    return {"contents": contents}


@router.post("/contents")
async def add_memory_content(context_id: str, content_type: str, content_data: dict):
    """添加记忆内容到特定上下文"""
    success = global_memory_manager.add_memory_content(context_id, content_type, content_data)
    if success:
        return {"success": True, "message": "记忆内容添加成功"}
    else:
        return {"success": False, "message": "添加记忆内容失败"}


@router.put("/contexts/{context_id}/description")
async def update_context_description(context_id: str, description: str):
    """更新记忆上下文描述"""
    success = global_memory_manager.update_context_description(context_id, description)
    if success:
        return {"success": True, "message": "记忆上下文描述更新成功"}
    else:
        return {"success": False, "message": "更新记忆上下文描述失败"}
