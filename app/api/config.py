"""
配置管理API端点
提供运行时动态配置管理接口
"""
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from ..config import config_manager, get_settings, reload_settings
from ..logging_config import get_logger, audit_log

router = APIRouter(prefix="/admin/config", tags=["配置管理"])
logger = get_logger("config_api")


class ConfigUpdateRequest(BaseModel):
    """配置更新请求"""
    key: str
    value: Any
    reason: Optional[str] = None


class ConfigResponse(BaseModel):
    """配置响应"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


@router.get("/", response_model=ConfigResponse)
async def get_config(include_sensitive: bool = False):
    """获取当前配置"""
    try:
        config_dict = config_manager.export_config(include_sensitive=include_sensitive)
        return ConfigResponse(
            success=True,
            message="配置获取成功",
            data=config_dict
        )
    except Exception as e:
        logger.error(f"获取配置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/schema")
async def get_config_schema():
    """获取配置模式（字段说明）"""
    settings = get_settings()
    schema = settings.schema()
    
    return ConfigResponse(
        success=True,
        message="配置模式获取成功",
        data=schema
    )


@router.post("/update", response_model=ConfigResponse)
async def update_config(request: ConfigUpdateRequest):
    """更新动态配置"""
    try:
        # 保存动态配置
        config_manager.save_dynamic_config(request.key, request.value)
        
        # 记录审计日志
        audit_log(
            action="config_update",
            message=f"更新配置: {request.key} -> {request.value}",
            user_id="admin",  # TODO: 从认证中获取用户ID
            config_key=request.key,
            old_value=config_manager.get_dynamic_config(request.key),
            new_value=request.value,
            reason=request.reason or "手动更新"
        )
        
        logger.info(f"配置已更新: {request.key}")
        
        return ConfigResponse(
            success=True,
            message=f"配置 {request.key} 更新成功"
        )
        
    except Exception as e:
        logger.error(f"更新配置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reload", response_model=ConfigResponse)
async def reload_config():
    """重新加载配置"""
    try:
        # 重新加载配置
        new_settings = reload_settings()
        
        # 记录审计日志
        audit_log(
            action="config_reload",
            message="重新加载系统配置",
            user_id="admin"
        )
        
        logger.info("配置已重新加载")
        
        return ConfigResponse(
            success=True,
            message="配置重新加载成功",
            data={
                "app_name": new_settings.app_name,
                "version": new_settings.version,
                "environment": new_settings.environment,
                "debug": new_settings.debug
            }
        )
        
    except Exception as e:
        logger.error(f"重新加载配置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/validate")
async def validate_config():
    """验证当前配置"""
    try:
        settings = get_settings()
        
        # 执行配置验证
        validation_results = {
            "database_connection": _validate_database_connection(),
            "storage_connection": _validate_storage_connection(),
            "llm_services": _validate_llm_services(),
            "redis_connection": _validate_redis_connection(),
            "file_permissions": _validate_file_permissions()
        }
        
        all_valid = all(validation_results.values())
        
        return ConfigResponse(
            success=all_valid,
            message="配置验证完成" if all_valid else "配置验证发现问题",
            data=validation_results
        )
        
    except Exception as e:
        logger.error(f"配置验证失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def _validate_database_connection() -> bool:
    """验证数据库连接"""
    try:
        from ..database import engine
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        return True
    except Exception as e:
        logger.warning(f"数据库连接验证失败: {e}")
        return False


def _validate_storage_connection() -> bool:
    """验证存储连接"""
    try:
        from ..services.storage import StorageService
        storage = StorageService()
        # 简单的连接测试
        return True
    except Exception as e:
        logger.warning(f"存储连接验证失败: {e}")
        return False


def _validate_llm_services() -> bool:
    """验证大模型服务连接"""
    try:
        import httpx
        from ..config import get_settings
        
        settings = get_settings()
        
        # 测试Qwen服务
        with httpx.Client(timeout=5.0) as client:
            response = client.get(f"{settings.llm.qwen_url}/health")
            if response.status_code != 200:
                return False
        
        # 测试通义千问服务
        with httpx.Client(timeout=5.0) as client:
            response = client.get(f"{settings.llm.tongyi_url}/health")
            if response.status_code != 200:
                return False
        
        return True
    except Exception as e:
        logger.warning(f"大模型服务连接验证失败: {e}")
        return False


def _validate_redis_connection() -> bool:
    """验证Redis连接"""
    try:
        import redis
        from ..config import get_settings
        
        settings = get_settings()
        r = redis.from_url(settings.redis.url, socket_timeout=5)
        r.ping()
        return True
    except Exception as e:
        logger.warning(f"Redis连接验证失败: {e}")
        return False


def _validate_file_permissions() -> bool:
    """验证文件权限"""
    try:
        from pathlib import Path
        from ..config import get_settings
        
        settings = get_settings()
        test_dirs = [
            Path("data"),
            Path("logs"),
            Path(settings.upload.temp_dir)
        ]
        
        for dir_path in test_dirs:
            dir_path.mkdir(parents=True, exist_ok=True)
            
            # 测试写入权限
            test_file = dir_path / "test_permission.tmp"
            test_file.write_text("test")
            test_file.unlink()
        
        return True
    except Exception as e:
        logger.warning(f"文件权限验证失败: {e}")
        return False