#!/usr/bin/env python3
"""
test_config.py
模块2验证脚本
运行：python test_config.py
"""

from config.loader import load_models

def main():
    print("=" * 60)
    print("🔧 模块2验证：配置加载测试")
    print("=" * 60)
    
    try:
        models = load_models()
        print(f"\n✅ 成功加载 {len(models)} 个模型：\n")
        
        for i, m in enumerate(models, 1):
            # 安全打印密钥：只显示前20个字符
            key_display = m.api_key[:20] + "..." if len(m.api_key) > 20 else m.api_key
            
            print(f"【模型 {i}】{m.name}")
            print(f"  厂商:       {m.provider}")
            print(f"  模型ID:     {m.model_id}")
            print(f"  接口地址:   {m.base_url}")
            print(f"  API密钥:    {key_display}")
            print(f"  支持方式:   {', '.join(m.supported_methods)}")
            print(f"  大小限制:   {m.size_limit_mb}")
            print(f"  上下文窗口: {m.context_window} tokens")
            print(f"  备注:       {m.notes or '无'}")
            print()
            
    except ValueError as e:
        print(f"\n❌ 配置错误：{e}")
        return 1
    except FileNotFoundError as e:
        print(f"\n❌ 文件错误：{e}")
        return 1
    except Exception as e:
        print(f"\n❌ 未知错误：{type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("=" * 60)
    print("🎉 验证通过！模块2工作正常。")
    print("下一步：进入模块3（utils/ 工具模块）")
    print("=" * 60)
    return 0

if __name__ == "__main__":
    exit(main())