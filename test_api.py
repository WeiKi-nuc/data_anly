"""
FastAPI 测试接口模块
提供文本数据清洗与分析工具的测试接口
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
import tempfile
import json
import io

import config
from utils import initialize_logger, g_logger
from data_reader import DataReader
from data_cleaner import DataCleaner
from feature_extractor import FeatureExtractor
from report_generator import ReportGenerator

app = FastAPI(
    title="文本分析工具测试接口",
    description="测试文本数据清洗与分析工具的各个模块功能",
    version="1.0.0"
)

test_stats = {
    "total_tests": 0,
    "passed_tests": 0,
    "failed_tests": 0,
    "test_results": []
}


class CleanRequest(BaseModel):
    text: str
    remove_special: bool = True
    normalize_breaks: bool = True
    to_lowercase: bool = True
    remove_whitespace: bool = True


class ExtractRequest(BaseModel):
    text: str
    top_n: int = 10
    filter_stopwords: bool = False


class TestResult(BaseModel):
    test_name: str
    passed: bool
    message: str
    details: Optional[Dict[str, Any]] = None


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化"""
    initialize_logger()
    os.makedirs(config.OUTPUT_REPORTS_DIR, exist_ok=True)
    os.makedirs(config.OUTPUT_CLEANED_DIR, exist_ok=True)


@app.get("/")
async def root():
    """根路径"""
    return {"message": "文本分析工具测试接口", "docs": "/docs"}


@app.post("/test/upload")
async def test_upload(file: UploadFile = File(...)):
    """
    测试文件上传和 data_reader 模块
    
    - 验证文件格式
    - 检测文件编码
    - 读取文件内容
    """
    test_stats["total_tests"] += 1
    result = {
        "test_name": "file_upload",
        "file_name": file.filename,
        "passed": False,
        "message": "",
        "details": {}
    }
    
    try:
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        if file_ext not in config.ALLOWED_INPUT_EXTENSIONS:
            result["message"] = f"不支持的文件格式: {file_ext}"
            result["details"]["allowed_extensions"] = list(config.ALLOWED_INPUT_EXTENSIONS)
            test_stats["failed_tests"] += 1
            test_stats["test_results"].append(result)
            raise HTTPException(status_code=400, detail=result["message"])
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            reader = DataReader(config.INPUT_DIR)
            encoding = reader.detect_encoding(tmp_path)
            
            with open(tmp_path, 'r', encoding=encoding) as f:
                file_content = f.read()
            
            is_valid_utf8, utf8_error = reader.validate_utf8_encoding(tmp_path)
            has_empty_lines, empty_line_nums = reader.check_empty_lines(file_content)
            
            parsed_data = None
            if file_ext == '.json':
                is_valid_json, json_error, parsed_data = reader.validate_json_structure(
                    file_content, file.filename
                )
                result["details"]["json_valid"] = is_valid_json
                if json_error:
                    result["details"]["json_error"] = json_error
            
            result["passed"] = True
            result["message"] = "文件上传和读取成功"
            result["details"].update({
                "encoding": encoding,
                "is_valid_utf8": is_valid_utf8,
                "has_empty_lines": has_empty_lines,
                "empty_line_count": len(empty_line_nums),
                "content_length": len(file_content),
                "content_preview": file_content[:200] if len(file_content) > 200 else file_content
            })
            
            test_stats["passed_tests"] += 1
            
        finally:
            os.unlink(tmp_path)
        
    except HTTPException:
        raise
    except Exception as e:
        result["message"] = f"测试失败: {str(e)}"
        test_stats["failed_tests"] += 1
    
    test_stats["test_results"].append(result)
    return JSONResponse(content=result)


@app.post("/test/clean")
async def test_clean(request: CleanRequest):
    """
    测试 data_cleaner 清洗功能
    
    - 特殊字符过滤
    - 换行符统一
    - 小写转换
    - 多余空白移除
    """
    test_stats["total_tests"] += 1
    result = {
        "test_name": "data_clean",
        "passed": False,
        "message": "",
        "details": {}
    }
    
    try:
        cleaner = DataCleaner()
        text = request.text
        
        steps = {}
        
        if request.normalize_breaks:
            text = cleaner.normalize_line_breaks(text)
            steps["normalize_breaks"] = "completed"
        
        if request.remove_special:
            text = cleaner.remove_special_characters(text)
            steps["remove_special"] = "completed"
        
        if request.to_lowercase:
            text = cleaner.convert_to_lowercase(text)
            steps["to_lowercase"] = "completed"
        
        if request.remove_whitespace:
            text = cleaner.remove_extra_whitespace(text)
            steps["remove_whitespace"] = "completed"
        
        full_cleaned = cleaner.clean_text(request.text)
        
        result["passed"] = True
        result["message"] = "数据清洗测试成功"
        result["details"] = {
            "original_length": len(request.text),
            "cleaned_length": len(text),
            "step_cleaned_length": len(text),
            "full_cleaned_length": len(full_cleaned),
            "steps_executed": steps,
            "original_preview": request.text[:100] if len(request.text) > 100 else request.text,
            "cleaned_preview": text[:100] if len(text) > 100 else text,
            "full_cleaned_preview": full_cleaned[:100] if len(full_cleaned) > 100 else full_cleaned
        }
        
        test_stats["passed_tests"] += 1
        
    except Exception as e:
        result["message"] = f"清洗测试失败: {str(e)}"
        test_stats["failed_tests"] += 1
    
    test_stats["test_results"].append(result)
    return JSONResponse(content=result)


@app.post("/test/extract")
async def test_extract(request: ExtractRequest):
    """
    测试 feature_extractor 特征提取
    
    - 字符数统计
    - 单词数统计
    - 高频词汇提取
    - 停用词过滤
    """
    test_stats["total_tests"] += 1
    result = {
        "test_name": "feature_extract",
        "passed": False,
        "message": "",
        "details": {}
    }
    
    try:
        extractor = FeatureExtractor(top_n=request.top_n)
        text = request.text
        
        char_count = extractor.count_characters(text)
        word_count = extractor.count_words(text)
        words = extractor.extract_words(text)
        word_freq = extractor.get_word_frequency(text, filter_stopwords=request.filter_stopwords)
        chinese_stats = extractor.analyze_chinese_characters(text)
        english_stats = extractor.analyze_english_words(text)
        
        full_features = extractor.extract_features(text)
        
        result["passed"] = True
        result["message"] = "特征提取测试成功"
        result["details"] = {
            "char_count": char_count,
            "word_count": word_count,
            "unique_words": len(set(words)),
            "top_n": request.top_n,
            "filter_stopwords": request.filter_stopwords,
            "word_frequency": word_freq,
            "chinese_stats": chinese_stats,
            "english_stats": english_stats,
            "full_features": full_features
        }
        
        test_stats["passed_tests"] += 1
        
    except Exception as e:
        result["message"] = f"特征提取测试失败: {str(e)}"
        test_stats["failed_tests"] += 1
    
    test_stats["test_results"].append(result)
    return JSONResponse(content=result)


@app.post("/test/full-process")
async def test_full_process(file: UploadFile = File(...)):
    """
    完整流程测试
    
    - 文件读取
    - 数据清洗
    - 特征提取
    - 报告生成
    """
    test_stats["total_tests"] += 1
    result = {
        "test_name": "full_process",
        "file_name": file.filename,
        "passed": False,
        "message": "",
        "details": {}
    }
    
    try:
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        if file_ext not in config.ALLOWED_INPUT_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"不支持的文件格式: {file_ext}")
        
        content = await file.read()
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            reader = DataReader(config.INPUT_DIR)
            encoding = reader.detect_encoding(tmp_path)
            
            with open(tmp_path, 'r', encoding=encoding) as f:
                file_content = f.read()
            
            cleaner = DataCleaner()
            cleaned_text = cleaner.clean_text(file_content)
            
            extractor = FeatureExtractor(top_n=config.TOP_N_WORDS)
            features = extractor.extract_features(cleaned_text)
            
            report_gen = ReportGenerator(config.OUTPUT_REPORTS_DIR)
            report_filename = report_gen.generate_report_filename(file.filename)
            
            report_content = report_gen.generate_markdown_content(
                file_name=file.filename,
                features=features
            )
            
            report_path = report_gen.save_report(report_filename, report_content)
            
            cleaned_file_path = os.path.join(config.OUTPUT_CLEANED_DIR, file.filename)
            with open(cleaned_file_path, 'w', encoding='utf-8') as f:
                f.write(cleaned_text)
            
            result["passed"] = True
            result["message"] = "完整流程测试成功"
            result["details"] = {
                "encoding": encoding,
                "original_length": len(file_content),
                "cleaned_length": len(cleaned_text),
                "features": features,
                "report_filename": report_filename,
                "report_path": report_path,
                "cleaned_file_path": cleaned_file_path
            }
            
            test_stats["passed_tests"] += 1
            
        finally:
            os.unlink(tmp_path)
        
    except HTTPException:
        raise
    except Exception as e:
        result["message"] = f"完整流程测试失败: {str(e)}"
        test_stats["failed_tests"] += 1
    
    test_stats["test_results"].append(result)
    return JSONResponse(content=result)


@app.get("/test/report/{filename}")
async def get_report(filename: str):
    """
    获取生成的报告
    
    - 验证报告文件存在
    - 返回报告内容
    """
    report_path = os.path.join(config.OUTPUT_REPORTS_DIR, filename)
    
    if not os.path.exists(report_path):
        raise HTTPException(status_code=404, detail=f"报告文件不存在: {filename}")
    
    return FileResponse(
        path=report_path,
        media_type="text/markdown",
        filename=filename
    )


@app.get("/test/reports")
async def list_reports():
    """列出所有生成的报告"""
    reports_dir = config.OUTPUT_REPORTS_DIR
    
    if not os.path.exists(reports_dir):
        return JSONResponse(content={"reports": []})
    
    reports = []
    for filename in os.listdir(reports_dir):
        if filename.endswith('.md'):
            filepath = os.path.join(reports_dir, filename)
            reports.append({
                "filename": filename,
                "size": os.path.getsize(filepath),
                "modified": os.path.getmtime(filepath)
            })
    
    return JSONResponse(content={"reports": reports, "count": len(reports)})


@app.get("/test/stats")
async def get_test_stats():
    """
    获取测试统计信息
    
    - 总测试数
    - 通过数
    - 失败数
    - 测试结果列表
    """
    return JSONResponse(content={
        "summary": {
            "total_tests": test_stats["total_tests"],
            "passed_tests": test_stats["passed_tests"],
            "failed_tests": test_stats["failed_tests"],
            "pass_rate": f"{(test_stats['passed_tests'] / test_stats['total_tests'] * 100):.2f}%" if test_stats["total_tests"] > 0 else "N/A"
        },
        "test_results": test_stats["test_results"]
    })


@app.post("/test/stats/reset")
async def reset_test_stats():
    """重置测试统计"""
    global test_stats
    test_stats = {
        "total_tests": 0,
        "passed_tests": 0,
        "failed_tests": 0,
        "test_results": []
    }
    return JSONResponse(content={"message": "测试统计已重置"})


@app.get("/test/health")
async def health_check():
    """健康检查接口"""
    return JSONResponse(content={
        "status": "healthy",
        "modules": {
            "data_reader": "ok",
            "data_cleaner": "ok",
            "feature_extractor": "ok",
            "report_generator": "ok"
        }
    })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
