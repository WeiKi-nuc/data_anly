"""
FastAPI 测试接口
用于验证文本数据清洗与分析工具各模块功能
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
import os
import tempfile
import json
from typing import Dict, Any, Optional

# 导入核心模块
from data_reader import DataReader
from data_cleaner import DataCleaner
from feature_extractor import FeatureExtractor
from report_generator import ReportGenerator
from utils import (
    initialize_logger,
    ensure_output_directories,
    is_allowed_file_type,
    ValidationError,
    EncodingError,
    ProcessingError,
    g_logger
)

app = FastAPI(title="文本分析工具测试接口")

# 初始化
initialize_logger()
ensure_output_directories()

# 测试统计
test_stats = {
    "total_tests": 0,
    "passed_tests": 0,
    "failed_tests": 0,
    "test_results": []
}


class TextData(BaseModel):
    text: str


class CleanRequest(BaseModel):
    content: str


class ExtractRequest(BaseModel):
    content: str
    top_n: Optional[int] = 10


def reset_test_stats():
    """重置测试统计"""
    global test_stats
    test_stats = {
        "total_tests": 0,
        "passed_tests": 0,
        "failed_tests": 0,
        "test_results": []
    }


def record_test_result(test_name: str, passed: bool, message: str = "", data: Any = None):
    """记录测试结果"""
    global test_stats
    test_stats["total_tests"] += 1
    if passed:
        test_stats["passed_tests"] += 1
    else:
        test_stats["failed_tests"] += 1

    test_stats["test_results"].append({
        "test_name": test_name,
        "passed": passed,
        "message": message,
        "data": data
    })


@app.post("/test/upload", summary="测试文件上传与读取")
async def test_upload(file: UploadFile = File(...)):
    """
    测试文件上传与 data_reader 模块功能
    """
    test_name = f"文件上传测试 - {file.filename}"

    try:
        # 检查文件类型
        if not is_allowed_file_type(file.filename):
            record_test_result(test_name, False, f"不支持的文件类型: {file.filename}")
            raise HTTPException(status_code=400, detail=f"不支持的文件类型，仅允许: .txt, .json")

        # 读取文件内容
        content = await file.read()
        
        # 检测编码（直接使用编码检测逻辑）
        def detect_encoding(data: bytes) -> str:
            # 检测BOM
            if data.startswith(b'\xef\xbb\xbf'):
                return 'utf-8-sig'
            elif data.startswith(b'\xff\xfe'):
                return 'utf-16-le'
            elif data.startswith(b'\xfe\xff'):
                return 'utf-16-be'
            else:
                # 尝试UTF-8解码
                try:
                    data.decode('utf-8')
                    return 'utf-8'
                except UnicodeDecodeError:
                    # 尝试其他常见编码
                    for enc in ['gbk', 'gb2312', 'latin-1', 'cp1252']:
                        try:
                            data.decode(enc)
                            return enc
                        except UnicodeDecodeError:
                            continue
                    return 'utf-8'  # 默认使用utf-8

        detected_encoding = detect_encoding(content)
        
        # 读取文件内容
        file_content = content.decode(detected_encoding)

        result = {
            "filename": file.filename,
            "detected_encoding": detected_encoding,
            "content_length": len(file_content),
            "content_preview": file_content[:500] if len(file_content) > 500 else file_content
        }

        record_test_result(test_name, True, f"文件读取成功，编码: {detected_encoding}", result)
        return JSONResponse(content={
            "status": "success",
            "message": "文件上传测试成功",
            "data": result
        })

    except HTTPException:
        raise
    except Exception as e:
        record_test_result(test_name, False, str(e))
        raise HTTPException(status_code=500, detail=f"处理失败: {str(e)}")


@app.post("/test/clean", summary="测试数据清洗功能")
async def test_clean(request: CleanRequest):
    """
    测试 data_cleaner 模块清洗功能
    """
    test_name = "数据清洗测试"

    try:
        cleaner = DataCleaner()
        cleaned_content = cleaner.clean_text(request.content)

        result = {
            "original_length": len(request.content),
            "cleaned_length": len(cleaned_content),
            "original_content": request.content,
            "cleaned_content": cleaned_content
        }

        record_test_result(test_name, True, "数据清洗成功", result)
        return JSONResponse(content={
            "status": "success",
            "message": "数据清洗测试成功",
            "data": result
        })

    except Exception as e:
        record_test_result(test_name, False, str(e))
        raise HTTPException(status_code=500, detail=f"清洗失败: {str(e)}")


@app.post("/test/extract", summary="测试特征提取功能")
async def test_extract(request: ExtractRequest):
    """
    测试 feature_extractor 模块特征提取功能
    """
    test_name = "特征提取测试"

    try:
        extractor = FeatureExtractor(top_n=request.top_n)
        features = extractor.extract_features(request.content)

        result = {
            "content_length": len(request.content),
            "features": features
        }

        record_test_result(test_name, True, "特征提取成功", result)
        return JSONResponse(content={
            "status": "success",
            "message": "特征提取测试成功",
            "data": result
        })

    except Exception as e:
        record_test_result(test_name, False, str(e))
        raise HTTPException(status_code=500, detail=f"特征提取失败: {str(e)}")


@app.post("/test/full-process", summary="完整流程测试")
async def test_full_process(file: UploadFile = File(...)):
    """
    测试完整流程：上传 -> 读取 -> 清洗 -> 特征提取 -> 报告生成
    """
    test_name = f"完整流程测试 - {file.filename}"

    try:
        # 1. 读取文件内容
        content = await file.read()
        
        # 2. 检测编码
        def detect_encoding(data: bytes) -> str:
            # 检测BOM
            if data.startswith(b'\xef\xbb\xbf'):
                return 'utf-8-sig'
            elif data.startswith(b'\xff\xfe'):
                return 'utf-16-le'
            elif data.startswith(b'\xfe\xff'):
                return 'utf-16-be'
            else:
                # 尝试UTF-8解码
                try:
                    data.decode('utf-8')
                    return 'utf-8'
                except UnicodeDecodeError:
                    # 尝试其他常见编码
                    for enc in ['gbk', 'gb2312', 'latin-1', 'cp1252']:
                        try:
                            data.decode(enc)
                            return enc
                        except UnicodeDecodeError:
                            continue
                    return 'utf-8'  # 默认使用utf-8

        detected_encoding = detect_encoding(content)
        file_content = content.decode(detected_encoding)

        # 3. 清洗数据
        cleaner = DataCleaner()
        cleaned_content = cleaner.clean_text(file_content)

        # 4. 特征提取
        extractor = FeatureExtractor()
        features = extractor.extract_features(cleaned_content)

        # 5. 生成报告
        report_generator = ReportGenerator(output_dir="./test_reports")
        report_name = report_generator.generate_report_filename(file.filename)
        report_content = report_generator.generate_markdown_content(file.filename, features)
        report_path = report_generator.save_report(report_name, report_content)

        result = {
            "filename": file.filename,
            "detected_encoding": detected_encoding,
            "original_length": len(file_content),
            "cleaned_length": len(cleaned_content),
            "features": features,
            "report_path": report_path,
            "report_name": report_name
        }

        record_test_result(test_name, True, "完整流程测试成功", result)
        return JSONResponse(content={
            "status": "success",
            "message": "完整流程测试成功",
            "data": result
        })

    except Exception as e:
        record_test_result(test_name, False, str(e))
        raise HTTPException(status_code=500, detail=f"处理失败: {str(e)}")


@app.get("/test/report/{filename}", summary="获取生成的报告")
async def get_report(filename: str):
    """
    获取生成的报告文件
    """
    report_path = os.path.join("./test_reports", filename)
    if not os.path.exists(report_path):
        raise HTTPException(status_code=404, detail="报告不存在")

    return FileResponse(report_path, media_type="text/markdown", filename=filename)


@app.get("/test/stats", summary="获取测试统计信息")
async def get_stats():
    """
    获取测试统计信息
    """
    return JSONResponse(content={
        "status": "success",
        "data": test_stats
    })


@app.post("/test/reset", summary="重置测试统计")
async def reset_stats():
    """
    重置测试统计信息
    """
    reset_test_stats()
    return JSONResponse(content={
        "status": "success",
        "message": "测试统计已重置"
    })


@app.post("/test/clean-file", summary="测试文件清洗")
async def test_clean_file(file: UploadFile = File(...)):
    """
    测试文件清洗功能
    """
    test_name = f"文件清洗测试 - {file.filename}"

    try:
        content = await file.read()
        text_content = content.decode('utf-8')

        cleaner = DataCleaner()
        cleaned_content = cleaner.clean_text(text_content)

        result = {
            "filename": file.filename,
            "original_length": len(text_content),
            "cleaned_length": len(cleaned_content),
            "cleaned_content": cleaned_content
        }

        record_test_result(test_name, True, "文件清洗成功", result)
        return JSONResponse(content={
            "status": "success",
            "message": "文件清洗测试成功",
            "data": result
        })

    except Exception as e:
        record_test_result(test_name, False, str(e))
        raise HTTPException(status_code=500, detail=f"清洗失败: {str(e)}")


@app.post("/test/extract-file", summary="测试文件特征提取")
async def test_extract_file(file: UploadFile = File(...), top_n: int = 10):
    """
    测试文件特征提取功能
    """
    test_name = f"文件特征提取测试 - {file.filename}"

    try:
        content = await file.read()
        text_content = content.decode('utf-8')

        extractor = FeatureExtractor(top_n=top_n)
        features = extractor.extract_features(text_content)

        result = {
            "filename": file.filename,
            "content_length": len(text_content),
            "features": features
        }

        record_test_result(test_name, True, "文件特征提取成功", result)
        return JSONResponse(content={
            "status": "success",
            "message": "文件特征提取测试成功",
            "data": result
        })

    except Exception as e:
        record_test_result(test_name, False, str(e))
        raise HTTPException(status_code=500, detail=f"特征提取失败: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
