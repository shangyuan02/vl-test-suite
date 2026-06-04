#!/usr/bin/env python3
"""
vl-eval 主入口
控制执行顺序：P0 -> P1 -> P2
支持：按模型过滤、阶段跳过、失败继续
"""

import subprocess
import sys
import json
from datetime import datetime
from pathlib import Path

# ========== 配置区 ==========
STAGES = [
    ("P0-连通性", "tests/test_p0_connectivity.py"),
    ("P1-图像边界", "tests/test_p1_image_boundary.py"),
    ("P2-视频基础", "tests/test_p2_video_basic.py"),
]

RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(exist_ok=True)

# ========== 核心函数 ==========

def run_stage(stage_name: str, test_path: str, models_filter: list[str] = None) -> dict:
    """
    执行单个测试阶段
    返回: {"stage": str, "passed": int, "failed": int, "skipped": int, "log": Path}
    """
    print(f"\n{'='*70}")
    print(f"【{stage_name}】开始执行")
    print(f"{'='*70}")
    
    # 构建pytest命令
    cmd = ["pytest", test_path, "-v", "--tb=short", "--no-header"]
    if models_filter:
        # 通过环境变量传递模型过滤列表
        env = {"VL_EVAL_MODELS_FILTER": ",".join(models_filter)}
    else:
        env = None
    
    # 执行并捕获输出
    log_file = RESULTS_DIR / f"{stage_name.replace('/', '-')}_{datetime.now():%H%M%S}.log"
    with open(log_file, "w") as f:
        result = subprocess.run(
            cmd,
            env=env,
            stdout=f,
            stderr=subprocess.STDOUT,
            text=True
        )
    
    # 解析结果（pytest退出码：0=全过，1=有失败，2=测试收集错误，3=内部错误，4=pytest命令错误，5=无测试收集）
    summary = parse_pytest_result(log_file, result.returncode)
    summary["stage"] = stage_name
    summary["log"] = str(log_file)
    
    # 控制台打印摘要
    print_summary(summary)
    
    return summary

def parse_pytest_result(log_path: Path, exit_code: int) -> dict:
    """解析pytest日志，提取通过/失败/跳过数量"""
    # 实现略：读取日志文件，用正则匹配 "passed", "failed", "skipped"
    pass

def print_summary(summary: dict):
    """打印单阶段摘要"""
    status = "✅ 全部通过" if summary["failed"] == 0 else f"⚠️ {summary['failed']}项失败"
    print(f"结果: {status} | 通过:{summary['passed']} 失败:{summary['failed']} 跳过:{summary['skipped']}")
    print(f"日志: {summary['log']}")

def main():
    """主流程：顺序执行所有阶段"""
    print(f"vl-eval 开始执行 | {datetime.now()}")
    
    all_results = []
    for stage_name, test_path in STAGES:
        # 失败不中断，继续下一阶段
        result = run_stage(stage_name, test_path)
        all_results.append(result)
    
    # 最终汇总
    print(f"\n{'='*70}")
    print("【执行完成】")
    for r in all_results:
        print(f"  {r['stage']}: 通过{r['passed']} 失败{r['failed']}")
    
    # 写JSON汇总
    summary_path = RESULTS_DIR / f"summary_{datetime.now():%Y%m%d_%H%M%S}.json"
    with open(summary_path, "w") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\n汇总文件: {summary_path}")

if __name__ == "__main__":
    main()