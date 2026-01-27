#!/usr/bin/env python3
"""
时序预测模型下载脚本

功能：
1. 下载 HuggingFace 基础模型 (TimesFM, Chronos)
2. 下载预训练深度学习模型权重
3. 验证模型完整性

用法：
    python scripts/download_forecast_models.py [--all|--foundation|--deep]

环境变量：
    GMCP_TS_MODEL_PATH: 模型存储路径 (默认: data/models)
    HF_HOME: HuggingFace 缓存路径
"""

import argparse
import hashlib
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ============================================
# 配置
# ============================================

MODEL_DIR = Path(os.getenv("GMCP_TS_MODEL_PATH", "data/models"))

# HuggingFace 基础模型
HF_MODELS: Dict[str, dict] = {
    "timesfm": {
        "model_id": "google/timesfm-1.0-200m",
        "description": "Google 时序基础模型",
        "size_gb": 0.8,
    },
    "chronos-small": {
        "model_id": "amazon/chronos-t5-small",
        "description": "Amazon Chronos T5-Small 概率预测模型",
        "size_gb": 0.3,
    },
    "chronos-base": {
        "model_id": "amazon/chronos-t5-base",
        "description": "Amazon Chronos T5-Base 概率预测模型",
        "size_gb": 1.0,
    },
    "chronos-large": {
        "model_id": "amazon/chronos-t5-large",
        "description": "Amazon Chronos T5-Large 概率预测模型",
        "size_gb": 3.0,
    },
}

# 深度学习预训练权重
# 注意：这些 URL 是示例，需要替换为实际的权重文件地址
# 可以从 Time-Series-Library 官方仓库获取或自行训练
PRETRAINED_WEIGHTS: Dict[str, dict] = {
    "patchtst_electricity_96_96": {
        "url": None,  # 需要配置实际 URL
        "model": "patchtst",
        "dataset": "electricity",
        "seq_len": 96,
        "pred_len": 96,
        "description": "PatchTST 电力数据集预训练权重",
        "md5": None,
    },
    "informer_electricity_96_96": {
        "url": None,
        "model": "informer",
        "dataset": "electricity",
        "seq_len": 96,
        "pred_len": 96,
        "description": "Informer 电力数据集预训练权重",
        "md5": None,
    },
    "autoformer_etth1_96_96": {
        "url": None,
        "model": "autoformer",
        "dataset": "etth1",
        "seq_len": 96,
        "pred_len": 96,
        "description": "Autoformer ETTh1数据集预训练权重",
        "md5": None,
    },
    "itransformer_weather_96_96": {
        "url": None,
        "model": "itransformer",
        "dataset": "weather",
        "seq_len": 96,
        "pred_len": 96,
        "description": "iTransformer 天气数据集预训练权重",
        "md5": None,
    },
    "timemixer_traffic_96_96": {
        "url": None,
        "model": "timemixer",
        "dataset": "traffic",
        "seq_len": 96,
        "pred_len": 96,
        "description": "TimeMixer 交通数据集预训练权重",
        "md5": None,
    },
    "timesnet_weather_96_96": {
        "url": None,
        "model": "timesnet",
        "dataset": "weather",
        "seq_len": 96,
        "pred_len": 96,
        "description": "TimesNet 天气数据集预训练权重",
        "md5": None,
    },
    "dlinear_electricity_96_96": {
        "url": None,
        "model": "dlinear",
        "dataset": "electricity",
        "seq_len": 96,
        "pred_len": 96,
        "description": "DLinear 电力数据集预训练权重",
        "md5": None,
    },
}


# ============================================
# 工具函数
# ============================================

def check_md5(file_path: Path, expected_md5: Optional[str]) -> bool:
    """验证文件 MD5"""
    if expected_md5 is None:
        return True

    md5_hash = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            md5_hash.update(chunk)

    actual_md5 = md5_hash.hexdigest()
    if actual_md5 != expected_md5:
        logger.warning(f"MD5 mismatch: expected {expected_md5}, got {actual_md5}")
        return False
    return True


def download_file(url: str, target_path: Path, expected_md5: Optional[str] = None) -> bool:
    """下载文件"""
    try:
        import requests
    except ImportError:
        logger.error("请安装 requests: pip install requests")
        return False

    try:
        logger.info(f"Downloading: {url}")
        response = requests.get(url, stream=True, timeout=300)
        response.raise_for_status()

        total_size = int(response.headers.get("content-length", 0))
        downloaded = 0

        target_path.parent.mkdir(parents=True, exist_ok=True)
        with open(target_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    progress = downloaded / total_size * 100
                    print(f"\r  Progress: {progress:.1f}%", end="", flush=True)

        print()  # 换行

        if expected_md5 and not check_md5(target_path, expected_md5):
            logger.error(f"MD5 verification failed for {target_path}")
            target_path.unlink()
            return False

        logger.info(f"Downloaded: {target_path}")
        return True

    except Exception as e:
        logger.error(f"Download failed: {e}")
        return False


# ============================================
# 下载函数
# ============================================

def download_hf_models(models: Optional[List[str]] = None):
    """下载 HuggingFace 模型"""
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        logger.error("请安装 huggingface_hub: pip install huggingface_hub")
        return

    models_to_download = models or list(HF_MODELS.keys())

    for name in models_to_download:
        if name not in HF_MODELS:
            logger.warning(f"Unknown model: {name}")
            continue

        info = HF_MODELS[name]
        model_id = info["model_id"]
        cache_dir = MODEL_DIR / "foundation" / name.split("-")[0]  # chronos-small -> chronos
        cache_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Downloading {model_id} ({info['description']})...")
        logger.info(f"  Estimated size: {info['size_gb']} GB")
        logger.info(f"  Cache dir: {cache_dir}")

        try:
            snapshot_download(
                model_id,
                cache_dir=str(cache_dir),
                resume_download=True,
            )
            logger.info(f"  Downloaded successfully!")
        except Exception as e:
            logger.error(f"  Failed to download: {e}")


def download_pretrained_weights(models: Optional[List[str]] = None):
    """下载预训练权重"""
    models_to_download = models or list(PRETRAINED_WEIGHTS.keys())

    downloaded = 0
    skipped = 0
    failed = 0

    for name in models_to_download:
        if name not in PRETRAINED_WEIGHTS:
            logger.warning(f"Unknown weight: {name}")
            continue

        info = PRETRAINED_WEIGHTS[name]
        url = info["url"]

        if url is None:
            logger.warning(f"Skipping {name}: URL not configured")
            logger.info(f"  Description: {info['description']}")
            logger.info("  Please configure the download URL or train the model yourself")
            skipped += 1
            continue

        model_name = info["model"]
        target_dir = MODEL_DIR / "deep" / model_name
        target_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{model_name}_{info['dataset']}_{info['seq_len']}_{info['pred_len']}.pt"
        target_path = target_dir / filename

        if target_path.exists():
            logger.info(f"Skipping {name}: already exists")
            skipped += 1
            continue

        logger.info(f"Downloading {name}...")
        logger.info(f"  Description: {info['description']}")

        if download_file(url, target_path, info.get("md5")):
            downloaded += 1
        else:
            failed += 1

    logger.info(f"\nSummary: {downloaded} downloaded, {skipped} skipped, {failed} failed")


def create_directory_structure():
    """创建模型目录结构"""
    dirs = [
        MODEL_DIR / "classical",
        MODEL_DIR / "deep" / "dlinear",
        MODEL_DIR / "deep" / "patchtst",
        MODEL_DIR / "deep" / "itransformer",
        MODEL_DIR / "deep" / "timemixer",
        MODEL_DIR / "deep" / "informer",
        MODEL_DIR / "deep" / "autoformer",
        MODEL_DIR / "deep" / "timesnet",
        MODEL_DIR / "foundation" / "timesfm",
        MODEL_DIR / "foundation" / "chronos",
    ]

    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
        gitkeep = d / ".gitkeep"
        if not gitkeep.exists():
            gitkeep.touch()

    logger.info(f"Created directory structure at {MODEL_DIR}")


def list_available_models():
    """列出可用模型"""
    print("\n=== HuggingFace 基础模型 ===")
    for name, info in HF_MODELS.items():
        print(f"  {name}:")
        print(f"    Model ID: {info['model_id']}")
        print(f"    Description: {info['description']}")
        print(f"    Size: {info['size_gb']} GB")

    print("\n=== 深度学习预训练权重 ===")
    for name, info in PRETRAINED_WEIGHTS.items():
        status = "✅ URL configured" if info["url"] else "❌ URL not configured"
        print(f"  {name}:")
        print(f"    Model: {info['model']}")
        print(f"    Dataset: {info['dataset']}")
        print(f"    Seq/Pred: {info['seq_len']}/{info['pred_len']}")
        print(f"    Status: {status}")


def verify_installation():
    """验证已安装的模型"""
    print("\n=== 模型安装验证 ===")

    # 检查目录
    if not MODEL_DIR.exists():
        print(f"❌ Model directory not found: {MODEL_DIR}")
        return

    print(f"✅ Model directory: {MODEL_DIR}")

    # 检查基础模型
    print("\nFoundation Models:")
    for name, info in HF_MODELS.items():
        model_dir = MODEL_DIR / "foundation" / name.split("-")[0]
        if model_dir.exists() and any(model_dir.iterdir()):
            print(f"  ✅ {name}")
        else:
            print(f"  ❌ {name} (not found)")

    # 检查深度学习权重
    print("\nDeep Learning Weights:")
    for name, info in PRETRAINED_WEIGHTS.items():
        model_name = info["model"]
        filename = f"{model_name}_{info['dataset']}_{info['seq_len']}_{info['pred_len']}.pt"
        weight_path = MODEL_DIR / "deep" / model_name / filename
        if weight_path.exists():
            size_mb = weight_path.stat().st_size / (1024 * 1024)
            print(f"  ✅ {name} ({size_mb:.1f} MB)")
        else:
            print(f"  ❌ {name} (not found)")


# ============================================
# 主函数
# ============================================

def main():
    parser = argparse.ArgumentParser(
        description="Download time series forecasting models",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download all models
  python scripts/download_forecast_models.py --all

  # Download only foundation models
  python scripts/download_forecast_models.py --foundation

  # Download specific models
  python scripts/download_forecast_models.py --models chronos-small timesfm

  # List available models
  python scripts/download_forecast_models.py --list

  # Verify installation
  python scripts/download_forecast_models.py --verify
        """
    )

    parser.add_argument("--all", action="store_true", help="Download all models")
    parser.add_argument("--foundation", action="store_true", help="Download foundation models only")
    parser.add_argument("--deep", action="store_true", help="Download deep learning weights only")
    parser.add_argument("--models", nargs="+", help="Specific models to download")
    parser.add_argument("--list", action="store_true", help="List available models")
    parser.add_argument("--verify", action="store_true", help="Verify installed models")
    parser.add_argument("--init", action="store_true", help="Create directory structure only")

    args = parser.parse_args()

    # 列出模型
    if args.list:
        list_available_models()
        return

    # 验证安装
    if args.verify:
        verify_installation()
        return

    # 创建目录结构
    if args.init:
        create_directory_structure()
        return

    # 创建目录结构
    create_directory_structure()

    # 下载
    if args.all:
        download_hf_models()
        download_pretrained_weights()
    elif args.foundation:
        download_hf_models(args.models)
    elif args.deep:
        download_pretrained_weights(args.models)
    elif args.models:
        # 智能判断模型类型
        hf_models = [m for m in args.models if m in HF_MODELS]
        deep_models = [m for m in args.models if m in PRETRAINED_WEIGHTS]
        if hf_models:
            download_hf_models(hf_models)
        if deep_models:
            download_pretrained_weights(deep_models)
    else:
        parser.print_help()
        print("\n提示: 使用 --list 查看可用模型，使用 --all 下载全部")


if __name__ == "__main__":
    main()
