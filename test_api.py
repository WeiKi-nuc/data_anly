"""
FastAPI 文本数据清洗与分析工具测试接口
提供各模块功能的 HTTP 测试接口
"""

import os
import sys
import json
import tempfile
import shutil
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import JSONResponse, FileResponse, PlainTextResponse
from pydantic import BaseModel

# 导入核心模块
from data_reader import DataReader
from data_cleaner import DataCleaner
from feature_extractor import FeatureExtractor, format_top_words
from report_generator import ReportGenerator, generate_summary_report
from utils import initialize_logger, is_allowed_file_type, ValidationError, EncodingError, ProcessingError
import config

# 初始化日志
initialize_logger("test_api.log")

app = FastAPI(
    title="文本分析工具测试接口",
    description="FastAPI 文本数据清洗与分析工具测试服务",
    version="1.0.0"
)

# 测试统计信息
_test_stats = {
    "total_requests": 0,
    "successful_requests": 0,
    "failed_requests": 0,
    "test_start_time": datetime.now().isoformat(),
    "endpoints_called": {}
}

# 临时目录用于存储上传的文件
TEMP_DIR = tempfile.mkdtemp(prefix="text_analysis_test_")


class CleanTextRequest(BaseModel):
    """清洗文本请求模型"""
    text: str


class ExtractFeaturesRequest(BaseModel):
    """特征提取请求模型"""
    text: str
    filter_stopwords: bool = False


class ProcessRequest(BaseModel):
    """完整处理请求模型"""
    file_name: str
    content: str


def _update_stats(endpoint: str, success: bool):
    """更新测试统计信息"""
    _test_stats["total_requests"] += 1
    if success:
        _test_stats["successful_requests"] += 1
    else:
        _test_stats["failed_requests"] += 1
    
    if endpoint not in _test_stats["endpoints_called"]:
        _test_stats["endpoints_called"][endpoint] = {"count": 0, "success": 0, "failed": 0}
    
    _test_stats["endpoints_called"][endpoint]["count"] += 1
    if success:
        _test_stats["endpoints_called"][endpoint]["success"] += 1
    else:
        _test_stats["endpoints_called"][endpoint]["failed"] += 1


def detect_encoding_simple(file_path: str) -> str:
    """
    简单的编码检测函数（不依赖 DataReader 初始化）
    """
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            
            # 检测BOM
            if raw_data.startswith(b'\xef\xbb\xbf'):
                return 'utf-8-sig'
            elif raw_data.startswith(b'\xff\xfe'):
                return 'utf-16-le'
            elif raw_data.startswith(b'\xfe\xff'):
                return 'utf-16-be'
            else:
                # 尝试UTF-8解码
                try:
                    raw_data.decode('utf-8')
                    return 'utf-8'
                except UnicodeDecodeError:
                    # 尝试其他常见编码
                    for enc in ['gbk', 'gb2312', 'latin-1', 'cp1252']:
                        try:
                            raw_data.decode(enc)
                            return enc
                        except UnicodeDecodeError:
                            continue
                    else:
                        return 'utf-8'  # 默认使用utf-8
    except Exception as e:
        return 'utf-8'


def validate_json_structure_simple(content: str, file_name: str):
    """
    简单的 JSON 结构验证
    """
    try:
        data = json.loads(content)
        return True, None, data
    except json.JSONDecodeError as e:
        return False, f"JSON解析错误: {str(e)}", None


@app.post("/test/upload", response_class=JSONResponse)
async def test_upload(file: UploadFile = File(...)):
    """
    测试文件上传和 data_reader 模块
    
    - 验证文件格式（仅允许 .txt 和 .json）
    - 检测文件编码
    - 读取文件内容
    """
    endpoint = "/test/upload"
    result = {
        "file_name": file.filename,
        "file_size": 0,
        "encoding": None,
        "is_valid": False,
        "content_preview": None,
        "error": None,
        "parsed_data": None
    }
    
    try:
        # 验证文件类型
        if not is_allowed_file_type(file.filename):
            result["error"] = f"不支持的文件格式，仅允许: {config.ALLOWED_INPUT_EXTENSIONS}"
            _update_stats(endpoint, False)
            return JSONResponse(status_code=400, content=result)
        
        # 保存上传的文件到临时目录
        temp_file_path = os.path.join(TEMP_DIR, file.filename)
        content = await file.read()
        result["file_size"] = len(content)
        
        with open(temp_file_path, 'wb') as f:
            f.write(content)
        
        # 检测编码
        encoding = detect_encoding_simple(temp_file_path)
        result["encoding"] = encoding
        
        # 读取文件内容
        with open(temp_file_path, 'r', encoding=encoding) as f:
            file_content = f.read()
        
        result["content_preview"] = file_content[:500] + "..." if len(file_content) > 500 else file_content
        
        # 如果是 JSON 文件，验证结构
        if file.filename.lower().endswith('.json'):
            is_valid, error_msg, parsed_data = validate_json_structure_simple(file_content, file.filename)
            result["is_json_valid"] = is_valid
            result["json_error"] = error_msg
            result["parsed_data"] = parsed_data
        
        result["is_valid"] = True
        _update_stats(endpoint, True)
        
        # 清理临时文件
        os.remove(temp_file_path)
        
        return JSONResponse(status_code=200, content=result)
        
    except Exception as e:
        result["error"] = f"处理错误: {str(e)}"
        _update_stats(endpoint, False)
        return JSONResponse(status_code=500, content=result)


@app.post("/test/clean", response_class=JSONResponse)
async def test_clean(request: CleanTextRequest):
    """
    测试 data_cleaner 清洗功能
    
    - 特殊字符过滤（保留中英文、数字、空格）
    - 换行符统一（\r\n → \n）
    - 小写转换
    - 多余空白移除
    """
    endpoint = "/test/clean"
    
    try:
        cleaner = DataCleaner()
        
        original_text = request.text
        
        # 执行清洗步骤
        step1 = cleaner.normalize_line_breaks(original_text)
        step2 = cleaner.remove_special_characters(step1)
        step3 = cleaner.convert_to_lowercase(step2)
        step4 = cleaner.remove_extra_whitespace(step3)
        
        cleaned_text = step4
        
        result = {
            "original_text": original_text,
            "cleaned_text": cleaned_text,
            "steps": {
                "normalize_line_breaks": step1,
                "remove_special_characters": step2,
                "convert_to_lowercase": step3,
                "remove_extra_whitespace": step4
            },
            "stats": {
                "original_length": len(original_text),
                "cleaned_length": len(cleaned_text),
                "reduction": len(original_text) - len(cleaned_text)
            }
        }
        
        _update_stats(endpoint, True)
        return JSONResponse(status_code=200, content=result)
        
    except Exception as e:
        _update_stats(endpoint, False)
        raise HTTPException(status_code=500, detail=f"清洗失败: {str(e)}")


@app.post("/test/extract", response_class=JSONResponse)
async def test_extract(request: ExtractFeaturesRequest):
    """
    测试 feature_extractor 特征提取功能
    
    - 字符数统计
    - 单词数统计
    - 高频词汇提取（Top N）
    - 停用词过滤（可选）
    """
    endpoint = "/test/extract"
    
    try:
        extractor = FeatureExtractor(top_n=config.TOP_N_WORDS)
        
        text = request.text
        
        # 提取特征
        features = extractor.extract_features(text)
        
        # 停用词过滤后的高频词
        top_words_filtered = extractor.get_word_frequency(text, filter_stopwords=request.filter_stopwords)
        
        result = {
            "text_preview": text[:200] + "..." if len(text) > 200 else text,
            "features": {
                "char_count": features["char_count"],
                "word_count": features["word_count"],
                "top_words": features["top_words"],
                "top_words_filtered": top_words_filtered if request.filter_stopwords else None,
                "chinese_stats": features["chinese_stats"],
                "english_stats": features["english_stats"]
            },
            "filter_stopwords": request.filter_stopwords
        }
        
        _update_stats(endpoint, True)
        return JSONResponse(status_code=200, content=result)
        
    except Exception as e:
        _update_stats(endpoint, False)
        raise HTTPException(status_code=500, detail=f"特征提取失败: {str(e)}")


@app.post("/test/full-process", response_class=JSONResponse)
async def test_full_process(request: ProcessRequest):
    """
    完整流程测试
    
    依次执行：读取 → 清洗 → 特征提取 → 报告生成
    """
    endpoint = "/test/full-process"
    
    try:
        # 步骤1: 模拟读取（直接使用传入的内容）
        file_name = request.file_name
        content = request.content
        
        file_data = {
            "file_name": file_name,
            "content": content,
            "parsed_data": None,
            "is_valid": True
        }
        
        # 如果是 JSON 内容，尝试解析
        if file_name.lower().endswith('.json'):
            try:
                file_data["parsed_data"] = json.loads(content)
            except:
                pass
        
        # 步骤2: 数据清洗
        cleaner = DataCleaner()
        cleaned_data = cleaner.process_file(file_data)
        
        # 步骤3: 特征提取
        extractor = FeatureExtractor(top_n=config.TOP_N_WORDS)
        analysis_results = extractor.process_cleaned_data([cleaned_data])
        
        # 步骤4: 报告生成
        report_gen = ReportGenerator()
        reports = report_gen.generate_batch_reports(analysis_results)
        
        # 构建结果
        result = {
            "file_name": file_name,
            "process_steps": {
                "read": {"status": "success", "content_length": len(content)},
                "clean": {
                    "status": "success",
                    "original_content": cleaned_data.get("original_content", "")[:200] + "..." if len(cleaned_data.get("original_content", "")) > 200 else cleaned_data.get("original_content", ""),
                    "cleaned_content": cleaned_data.get("cleaned_content", "")[:200] + "..." if len(cleaned_data.get("cleaned_content", "")) > 200 else cleaned_data.get("cleaned_content", "")
                },
                "extract": {
                    "status": "success",
                    "features": analysis_results[0].get("features") if analysis_results else None,
                    "error": analysis_results[0].get("error") if analysis_results else None
                },
                "report": {
                    "status": "success" if reports and reports[0].get("status") == "成功" else "failed",
                    "report_file": reports[0].get("report_file") if reports else None,
                    "report_path": reports[0].get("report_path") if reports else None
                }
            }
        }
        
        _update_stats(endpoint, True)
        return JSONResponse(status_code=200, content=result)
        
    except Exception as e:
        _update_stats(endpoint, False)
        raise HTTPException(status_code=500, detail=f"完整流程处理失败: {str(e)}")


@app.post("/test/full-process-file", response_class=JSONResponse)
async def test_full_process_file(file: UploadFile = File(...)):
    """
    完整流程测试（文件上传版本）
    
    上传文件后依次执行：读取 → 清洗 → 特征提取 → 报告生成
    """
    endpoint = "/test/full-process-file"
    
    try:
        # 验证文件类型
        if not is_allowed_file_type(file.filename):
            _update_stats(endpoint, False)
            raise HTTPException(status_code=400, detail=f"不支持的文件格式，仅允许: {config.ALLOWED_INPUT_EXTENSIONS}")
        
        # 保存上传的文件
        temp_file_path = os.path.join(TEMP_DIR, file.filename)
        content = await file.read()
        
        with open(temp_file_path, 'wb') as f:
            f.write(content)
        
        # 检测编码并读取
        encoding = detect_encoding_simple(temp_file_path)
        
        with open(temp_file_path, 'r', encoding=encoding) as f:
            file_content = f.read()
        
        # 构建文件数据
        file_data = {
            "file_name": file.filename,
            "content": file_content,
            "parsed_data": None,
            "is_valid": True
        }
        
        # 如果是 JSON 文件，解析
        if file.filename.lower().endswith('.json'):
            try:
                file_data["parsed_data"] = json.loads(file_content)
            except:
                pass
        
        # 数据清洗
        cleaner = DataCleaner()
        cleaned_data = cleaner.process_file(file_data)
        
        # 特征提取
        extractor = FeatureExtractor(top_n=config.TOP_N_WORDS)
        analysis_results = extractor.process_cleaned_data([cleaned_data])
        
        # 报告生成
        report_gen = ReportGenerator()
        reports = report_gen.generate_batch_reports(analysis_results)
        
        # 读取生成的报告内容
        report_content = None
        if reports and reports[0].get("report_path"):
            try:
                with open(reports[0]["report_path"], 'r', encoding='utf-8') as f:
                    report_content = f.read()
            except:
                pass
        
        result = {
            "file_name": file.filename,
            "encoding": encoding,
            "process_result": {
                "clean": {
                    "original_length": len(cleaned_data.get("original_content", "")),
                    "cleaned_length": len(cleaned_data.get("cleaned_content", ""))
                },
                "extract": {
                    "features": analysis_results[0].get("features") if analysis_results else None
                },
                "report": {
                    "report_file": reports[0].get("report_file") if reports else None,
                    "report_content_preview": report_content[:500] + "..." if report_content and len(report_content) > 500 else report_content
                }
            }
        }
        
        # 清理临时文件
        os.remove(temp_file_path)
        
        _update_stats(endpoint, True)
        return JSONResponse(status_code=200, content=result)
        
    except Exception as e:
        _update_stats(endpoint, False)
        raise HTTPException(status_code=500, detail=f"处理失败: {str(e)}")


@app.get("/test/report/{filename}")
async def get_report(filename: str):
    """
    获取生成的报告文件
    
    - filename: 报告文件名（如 sample_analysis.md）
    """
    endpoint = "/test/report/{filename}"
    
    try:
        report_path = os.path.join(config.OUTPUT_REPORTS_DIR, filename)
        
        if not os.path.exists(report_path):
            _update_stats(endpoint, False)
            raise HTTPException(status_code=404, detail=f"报告文件不存在: {filename}")
        
        _update_stats(endpoint, True)
        return FileResponse(report_path, media_type="text/markdown", filename=filename)
        
    except HTTPException:
        raise
    except Exception as e:
        _update_stats(endpoint, False)
        raise HTTPException(status_code=500, detail=f"读取报告失败: {str(e)}")


@app.get("/test/stats", response_class=JSONResponse)
async def get_test_stats():
    """
    获取测试统计信息
    
    返回所有接口的调用统计
    """
    stats = {
        "total_requests": _test_stats["total_requests"],
        "successful_requests": _test_stats["successful_requests"],
        "failed_requests": _test_stats["failed_requests"],
        "success_rate": round(_test_stats["successful_requests"] / _test_stats["total_requests"] * 100, 2) if _test_stats["total_requests"] > 0 else 0,
        "test_start_time": _test_stats["test_start_time"],
        "endpoints": _test_stats["endpoints_called"]
    }
    
    return JSONResponse(status_code=200, content=stats)


@app.get("/test/reports/list", response_class=JSONResponse)
async def list_reports():
    """
    列出所有生成的报告文件
    """
    try:
        reports_dir = config.OUTPUT_REPORTS_DIR
        
        if not os.path.exists(reports_dir):
            return JSONResponse(status_code=200, content={"reports": []})
        
        reports = []
        for filename in os.listdir(reports_dir):
            if filename.endswith('.md'):
                file_path = os.path.join(reports_dir, filename)
                stat = os.stat(file_path)
                reports.append({
                    "filename": filename,
                    "size": stat.st_size,
                    "created": datetime.fromtimestamp(stat.st_ctime).isoformat()
                })
        
        return JSONResponse(status_code=200, content={"reports": reports})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取报告列表失败: {str(e)}")


@app.delete("/test/cleanup")
async def cleanup_temp_files():
    """
    清理临时文件和测试数据
    """
    global TEMP_DIR
    
    try:
        # 清理临时目录
        if os.path.exists(TEMP_DIR):
            shutil.rmtree(TEMP_DIR)
        
        # 重新创建临时目录
        TEMP_DIR = tempfile.mkdtemp(prefix="text_analysis_test_")
        
        return JSONResponse(status_code=200, content={"message": "临时文件已清理"})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清理失败: {str(e)}")


@app.get("/")
async def root():
    """API 根路径，返回可用接口列表"""
    return {
        "message": "文本分析工具测试接口",
        "version": "1.0.0",
        "endpoints": {
            "测试文件上传": "POST /test/upload",
            "测试数据清洗": "POST /test/clean",
            "测试特征提取": "POST /test/extract",
            "完整流程测试": "POST /test/full-process",
            "完整流程测试(文件)": "POST /test/full-process-file",
            "获取报告": "GET /test/report/{filename}",
            "列出报告": "GET /test/reports/list",
            "测试统计": "GET /test/stats",
            "清理临时文件": "DELETE /test/cleanup"
        },
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
