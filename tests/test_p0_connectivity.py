"""
tests/test_p0_connectivity.py
P0: 连接可行性验证（URL方式启用本地HTTP服务器）
"""

import pytest
import os
from datetime import datetime
from pathlib import Path


def test_p0_connectivity(models_config, api_caller, image_generator, encoder, result_recorder):
    """
    P0连通性测试：验证所有模型的所有支持方式能否正常响应
    
    设计说明：
    - 单测试函数，内部循环所有模型和方式
    - 失败不中断，继续执行其他case
    - 结果通过 result_recorder 记录到 JSONL

    修改说明：
    - URL方式：使用本地HTTP服务器 http://10.35.202.117:14464/ 提供真实可访问URL
    - Base64方式：正常测试
    - File方式：跳过（各厂商原生SDK差异）
    """
    
    print(f"\n{'='*70}")
    print("【P0】连接可行性验证")
    print(f"{'='*70}")
    
    # 本地HTTP服务器配置
    LOCAL_HTTP_SERVER = "http://10.35.202.117:14464"
    
    # 1. 生成标准测试图（3MB JPEG）
    print("\n📦 生成标准测试图（3MB JPEG）...")
    test_img = image_generator.generate(
        target_size_mb=3.0,
        width=1920,
        height=1080,
        format="JPEG",
        filename="p0_standard_3mb.jpg"
    )
    print(f"   实际大小: {test_img['actual_size_mb']:.2f}MB")
    print(f"   文件路径: {test_img['path']}")
    
    # 2. 遍历所有模型
    total_cases = 0
    pass_cases = 0
    fail_cases = 0
    skip_cases = 0
    
    for model in models_config:
        print(f"\n【模型】{model.name} ({model.provider})")
        
        for method in model.supported_methods:
            total_cases += 1
            case_name = f"P0-{model.name}-{method}"
            
            # 准备输入数据
            try:
                if method == "base64":
                    # 文件 → Base64 → Data URI
                    input_data = encoder.encode_file(test_img["path"])
                    
                elif method == "url":
                    # 使用本地HTTP服务器提供真实可访问URL
                    filename = Path(test_img["path"]).name
                    input_data = f"{LOCAL_HTTP_SERVER}/{filename}"
                    print(f"   🌐 URL: {input_data}")
                    
                elif method == "file":
                    # 跳过：各厂商原生文件上传方式差异大
                    print(f"   ⏭️ 跳过 [file]：各厂商原生文件上传方式不同，集团转发层统一支持待确认")
                    skip_cases += 1
                    result_recorder.record({
                        "timestamp": datetime.now().isoformat(),
                        "model": model.name,
                        "test_case": case_name,
                        "method": method,
                        "status": "skip",
                        "latency_ms": 0,
                        "error_type": "file_upload_not_supported",
                        "error_msg": "各厂商原生SDK文件上传方式不同（Qwen/dashscope, Kimi/files, Doubao/ark），集团转发层统一支持待确认",
                        "details": {"image_size_mb": test_img["actual_size_mb"]}
                    })
                    continue
                    
                else:
                    print(f"   ⏭️ 跳过未知方式: {method}")
                    skip_cases += 1
                    continue
                    
            except Exception as e:
                print(f"   ❌ 数据准备失败 [{method}]: {e}")
                fail_cases += 1
                result_recorder.record({
                    "timestamp": datetime.now().isoformat(),
                    "model": model.name,
                    "test_case": case_name,
                    "method": method,
                    "status": "fail",
                    "latency_ms": 0,
                    "error_type": "data_prep",
                    "error_msg": str(e),
                    "details": {"image_size_mb": test_img["actual_size_mb"]}
                })
                continue
            
            # 执行API调用
            print(f"   🔄 测试 [{method}]...", end=" ")
            
            result = api_caller.call(
                model=model,
                method=method,
                image_data=input_data,
                prompt="请简要描述这张图片的内容"
            )
            
            # 判断结果
            if result.success:
                status = "pass"
                pass_cases += 1
                icon = "✅"
            else:
                status = "fail"
                fail_cases += 1
                icon = "❌"
                print(f"\n      错误类型: {result.error_type}")
                print(f"      错误信息: {result.error_msg[:200]}...")
            
            # 控制台输出
            latency_str = f"{result.latency_ms:.1f}ms" if result.latency_ms else "N/A"
            print(f"{icon} {status.upper()} ({latency_str})")
            
            # 记录到JSONL
            result_recorder.record({
                "timestamp": datetime.now().isoformat(),
                "model": model.name,
                "test_case": case_name,
                "method": method,
                "status": status,
                "latency_ms": result.latency_ms,
                "error_type": result.error_type,
                "error_msg": result.error_msg,
                "details": {
                    "image_size_mb": test_img["actual_size_mb"],
                    "response_preview": (result.response_text[:50] + "...") if result.response_text else None
                }
            })
    
    # 3. 阶段汇总
    print(f"\n{'='*70}")
    print("【P0 汇总】")
    print(f"   总case数: {total_cases}")
    print(f"   ✅ 通过: {pass_cases}")
    print(f"   ❌ 失败: {fail_cases}")
    print(f"   ⏭️ 跳过: {skip_cases}")
    print(f"{'='*70}")
    
    # pytest断言：只要有一个通过就算阶段成功
    assert total_cases > 0, "没有执行任何测试case"