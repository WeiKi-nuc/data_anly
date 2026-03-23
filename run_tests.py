"""
自动化测试脚本
测试文本数据清洗与分析工具的各个模块功能
"""

import requests
import json
import os
import time
from typing import Dict, Any, List

BASE_URL = "http://localhost:8001"
TEST_DATA_DIR = os.path.join(os.path.dirname(__file__), "test_data")

test_results = {
    "total": 0,
    "passed": 0,
    "failed": 0,
    "tests": []
}


def log_test(test_name: str, passed: bool, message: str = "", details: Dict = None):
    """记录测试结果"""
    global test_results
    test_results["total"] += 1
    if passed:
        test_results["passed"] += 1
        status = "[PASS]"
    else:
        test_results["failed"] += 1
        status = "[FAIL]"
    
    result = {
        "name": test_name,
        "passed": passed,
        "message": message,
        "details": details or {}
    }
    test_results["tests"].append(result)
    
    print(f"{status}: {test_name}")
    if message:
        print(f"    {message}")
    if details and not passed:
        print(f"    Details: {json.dumps(details, ensure_ascii=False, indent=4)}")


def check_server_health() -> bool:
    """检查服务器是否运行"""
    try:
        response = requests.get(f"{BASE_URL}/test/health", timeout=5)
        return response.status_code == 200
    except:
        return False


def test_upload_txt():
    """测试上传 TXT 文件"""
    print("\n--- 测试上传 TXT 文件 ---")
    
    txt_file = os.path.join(TEST_DATA_DIR, "sample_en.txt")
    if not os.path.exists(txt_file):
        log_test("upload_txt", False, "测试文件不存在")
        return
    
    with open(txt_file, "rb") as f:
        files = {"file": ("sample_en.txt", f, "text/plain")}
        try:
            response = requests.post(f"{BASE_URL}/test/upload", files=files)
            data = response.json()
            
            if response.status_code == 200 and data.get("passed"):
                log_test("upload_txt", True, "TXT文件上传成功", {
                    "encoding": data.get("details", {}).get("encoding"),
                    "content_length": data.get("details", {}).get("content_length")
                })
            else:
                log_test("upload_txt", False, data.get("message", "上传失败"), data)
        except Exception as e:
            log_test("upload_txt", False, f"请求异常: {str(e)}")


def test_upload_json():
    """测试上传 JSON 文件"""
    print("\n--- 测试上传 JSON 文件 ---")
    
    json_file = os.path.join(TEST_DATA_DIR, "sample_mixed.json")
    if not os.path.exists(json_file):
        log_test("upload_json", False, "测试文件不存在")
        return
    
    with open(json_file, "rb") as f:
        files = {"file": ("sample_mixed.json", f, "application/json")}
        try:
            response = requests.post(f"{BASE_URL}/test/upload", files=files)
            data = response.json()
            
            if response.status_code == 200 and data.get("passed"):
                log_test("upload_json", True, "JSON文件上传成功", {
                    "json_valid": data.get("details", {}).get("json_valid")
                })
            else:
                log_test("upload_json", False, data.get("message", "上传失败"), data)
        except Exception as e:
            log_test("upload_json", False, f"请求异常: {str(e)}")


def test_upload_invalid_format():
    """测试上传不支持的格式"""
    print("\n--- 测试上传不支持的格式 ---")
    
    fake_file = b"This is a fake executable content"
    files = {"file": ("test.exe", fake_file, "application/octet-stream")}
    
    try:
        response = requests.post(f"{BASE_URL}/test/upload", files=files)
        
        if response.status_code == 400:
            log_test("upload_invalid_format", True, "正确拒绝了不支持的格式")
        else:
            log_test("upload_invalid_format", False, "应该返回400错误", {
                "status_code": response.status_code
            })
    except Exception as e:
        log_test("upload_invalid_format", False, f"请求异常: {str(e)}")


def test_upload_utf8_bom():
    """测试 UTF-8-BOM 编码文件"""
    print("\n--- 测试 UTF-8-BOM 编码文件 ---")
    
    bom_file = os.path.join(TEST_DATA_DIR, "sample_utf8_bom.txt")
    if not os.path.exists(bom_file):
        log_test("upload_utf8_bom", False, "测试文件不存在")
        return
    
    with open(bom_file, "rb") as f:
        files = {"file": ("sample_utf8_bom.txt", f, "text/plain")}
        try:
            response = requests.post(f"{BASE_URL}/test/upload", files=files)
            data = response.json()
            
            encoding = data.get("details", {}).get("encoding", "")
            if response.status_code == 200 and "utf-8" in encoding.lower():
                log_test("upload_utf8_bom", True, f"UTF-8-BOM编码检测成功: {encoding}")
            else:
                log_test("upload_utf8_bom", False, f"编码检测失败: {encoding}", data)
        except Exception as e:
            log_test("upload_utf8_bom", False, f"请求异常: {str(e)}")


def test_clean_special_chars():
    """测试特殊字符过滤"""
    print("\n--- 测试特殊字符过滤 ---")
    
    test_text = "Hello@World#Test$123!这是测试文本%&*()"
    payload = {
        "text": test_text,
        "remove_special": True,
        "normalize_breaks": False,
        "to_lowercase": False,
        "remove_whitespace": False
    }
    
    try:
        response = requests.post(f"{BASE_URL}/test/clean", json=payload)
        data = response.json()
        
        if response.status_code == 200 and data.get("passed"):
            cleaned = data.get("details", {}).get("cleaned_preview", "")
            has_special = any(c in cleaned for c in "@#$%&*()")
            
            if not has_special:
                log_test("clean_special_chars", True, "特殊字符已过滤", {
                    "original": test_text,
                    "cleaned": cleaned
                })
            else:
                log_test("clean_special_chars", False, "特殊字符未完全过滤", {
                    "cleaned": cleaned
                })
        else:
            log_test("clean_special_chars", False, data.get("message", "清洗失败"))
    except Exception as e:
        log_test("clean_special_chars", False, f"请求异常: {str(e)}")


def test_clean_line_breaks():
    """测试换行符统一"""
    print("\n--- 测试换行符统一 ---")
    
    test_text = "Line1\r\nLine2\rLine3\nLine4"
    payload = {
        "text": test_text,
        "remove_special": False,
        "normalize_breaks": True,
        "to_lowercase": False,
        "remove_whitespace": False
    }
    
    try:
        response = requests.post(f"{BASE_URL}/test/clean", json=payload)
        data = response.json()
        
        if response.status_code == 200 and data.get("passed"):
            cleaned = data.get("details", {}).get("cleaned_preview", "")
            has_crlf = "\r\n" in cleaned or "\r" in cleaned
            
            if not has_crlf:
                log_test("clean_line_breaks", True, "换行符已统一为\\n")
            else:
                log_test("clean_line_breaks", False, "换行符未完全统一", {
                    "cleaned_repr": repr(cleaned)
                })
        else:
            log_test("clean_line_breaks", False, data.get("message", "清洗失败"))
    except Exception as e:
        log_test("clean_line_breaks", False, f"请求异常: {str(e)}")


def test_clean_lowercase():
    """测试小写转换"""
    print("\n--- 测试小写转换 ---")
    
    test_text = "HELLO World TEST 文本"
    payload = {
        "text": test_text,
        "remove_special": False,
        "normalize_breaks": False,
        "to_lowercase": True,
        "remove_whitespace": False
    }
    
    try:
        response = requests.post(f"{BASE_URL}/test/clean", json=payload)
        data = response.json()
        
        if response.status_code == 200 and data.get("passed"):
            cleaned = data.get("details", {}).get("cleaned_preview", "")
            
            if cleaned == cleaned.lower():
                log_test("clean_lowercase", True, "小写转换成功", {
                    "original": test_text,
                    "cleaned": cleaned
                })
            else:
                log_test("clean_lowercase", False, "小写转换失败", {
                    "cleaned": cleaned
                })
        else:
            log_test("clean_lowercase", False, data.get("message", "清洗失败"))
    except Exception as e:
        log_test("clean_lowercase", False, f"请求异常: {str(e)}")


def test_clean_whitespace():
    """测试多余空白移除"""
    print("\n--- 测试多余空白移除 ---")
    
    test_text = "Hello    World    Test"
    payload = {
        "text": test_text,
        "remove_special": False,
        "normalize_breaks": False,
        "to_lowercase": False,
        "remove_whitespace": True
    }
    
    try:
        response = requests.post(f"{BASE_URL}/test/clean", json=payload)
        data = response.json()
        
        if response.status_code == 200 and data.get("passed"):
            cleaned = data.get("details", {}).get("cleaned_preview", "")
            has_multi_space = "  " in cleaned
            
            if not has_multi_space:
                log_test("clean_whitespace", True, "多余空白已移除", {
                    "original": test_text,
                    "cleaned": cleaned
                })
            else:
                log_test("clean_whitespace", False, "多余空白未完全移除", {
                    "cleaned": cleaned
                })
        else:
            log_test("clean_whitespace", False, data.get("message", "清洗失败"))
    except Exception as e:
        log_test("clean_whitespace", False, f"请求异常: {str(e)}")


def test_extract_char_count():
    """测试字符数统计"""
    print("\n--- 测试字符数统计 ---")
    
    test_text = "Hello World 你好世界"
    expected_count = len(test_text)
    payload = {
        "text": test_text,
        "top_n": 10,
        "filter_stopwords": False
    }
    
    try:
        response = requests.post(f"{BASE_URL}/test/extract", json=payload)
        data = response.json()
        
        if response.status_code == 200 and data.get("passed"):
            char_count = data.get("details", {}).get("char_count", 0)
            
            if char_count == expected_count:
                log_test("extract_char_count", True, f"字符数统计正确: {char_count}")
            else:
                log_test("extract_char_count", False, f"字符数统计错误: 期望 {expected_count}, 实际 {char_count}")
        else:
            log_test("extract_char_count", False, data.get("message", "提取失败"))
    except Exception as e:
        log_test("extract_char_count", False, f"请求异常: {str(e)}")


def test_extract_word_count():
    """测试单词数统计"""
    print("\n--- 测试单词数统计 ---")
    
    test_text = "Hello World Test One Two Three"
    expected_count = 6
    payload = {
        "text": test_text,
        "top_n": 10,
        "filter_stopwords": False
    }
    
    try:
        response = requests.post(f"{BASE_URL}/test/extract", json=payload)
        data = response.json()
        
        if response.status_code == 200 and data.get("passed"):
            word_count = data.get("details", {}).get("word_count", 0)
            
            if word_count == expected_count:
                log_test("extract_word_count", True, f"单词数统计正确: {word_count}")
            else:
                log_test("extract_word_count", False, f"单词数统计错误: 期望 {expected_count}, 实际 {word_count}")
        else:
            log_test("extract_word_count", False, data.get("message", "提取失败"))
    except Exception as e:
        log_test("extract_word_count", False, f"请求异常: {str(e)}")


def test_extract_top_words():
    """测试高频词汇提取"""
    print("\n--- 测试高频词汇提取 ---")
    
    test_text = "apple apple apple banana banana cherry"
    payload = {
        "text": test_text,
        "top_n": 3,
        "filter_stopwords": False
    }
    
    try:
        response = requests.post(f"{BASE_URL}/test/extract", json=payload)
        data = response.json()
        
        if response.status_code == 200 and data.get("passed"):
            word_freq = data.get("details", {}).get("word_frequency", [])
            
            if len(word_freq) > 0:
                top_word, top_count = word_freq[0]
                if top_word == "apple" and top_count == 3:
                    log_test("extract_top_words", True, f"高频词汇提取正确: {word_freq}")
                else:
                    log_test("extract_top_words", False, f"高频词汇提取错误: {word_freq}")
            else:
                log_test("extract_top_words", False, "未提取到高频词汇")
        else:
            log_test("extract_top_words", False, data.get("message", "提取失败"))
    except Exception as e:
        log_test("extract_top_words", False, f"请求异常: {str(e)}")


def test_extract_stopwords():
    """测试停用词过滤"""
    print("\n--- 测试停用词过滤 ---")
    
    test_text = "the quick brown fox jumps over the lazy dog"
    payload = {
        "text": test_text,
        "top_n": 10,
        "filter_stopwords": True
    }
    
    try:
        response = requests.post(f"{BASE_URL}/test/extract", json=payload)
        data = response.json()
        
        if response.status_code == 200 and data.get("passed"):
            word_freq = data.get("details", {}).get("word_frequency", [])
            words = [w for w, c in word_freq]
            
            stopwords = ["the", "over", "a", "an"]
            has_stopwords = any(w in stopwords for w in words)
            
            if not has_stopwords:
                log_test("extract_stopwords", True, "停用词已过滤", {
                    "filtered_words": words
                })
            else:
                log_test("extract_stopwords", False, "停用词未完全过滤", {
                    "words": words
                })
        else:
            log_test("extract_stopwords", False, data.get("message", "提取失败"))
    except Exception as e:
        log_test("extract_stopwords", False, f"请求异常: {str(e)}")


def test_full_pipeline():
    """测试完整流程"""
    print("\n--- 测试完整流程 ---")
    
    txt_file = os.path.join(TEST_DATA_DIR, "sample_en.txt")
    if not os.path.exists(txt_file):
        log_test("full_pipeline", False, "测试文件不存在")
        return
    
    with open(txt_file, "rb") as f:
        files = {"file": ("sample_en.txt", f, "text/plain")}
        try:
            response = requests.post(f"{BASE_URL}/test/full-process", files=files)
            data = response.json()
            
            if response.status_code == 200 and data.get("passed"):
                details = data.get("details", {})
                log_test("full_pipeline", True, "完整流程测试成功", {
                    "original_length": details.get("original_length"),
                    "cleaned_length": details.get("cleaned_length"),
                    "report_filename": details.get("report_filename"),
                    "char_count": details.get("features", {}).get("char_count"),
                    "word_count": details.get("features", {}).get("word_count")
                })
            else:
                log_test("full_pipeline", False, data.get("message", "完整流程失败"), data)
        except Exception as e:
            log_test("full_pipeline", False, f"请求异常: {str(e)}")


def test_report_generation():
    """测试报告生成"""
    print("\n--- 测试报告生成 ---")
    
    try:
        response = requests.get(f"{BASE_URL}/test/reports")
        data = response.json()
        
        if response.status_code == 200:
            reports = data.get("reports", [])
            log_test("report_generation", True, f"报告列表获取成功，共 {len(reports)} 个报告", {
                "reports": [r.get("filename") for r in reports]
            })
        else:
            log_test("report_generation", False, "获取报告列表失败")
    except Exception as e:
        log_test("report_generation", False, f"请求异常: {str(e)}")


def test_stats():
    """测试统计接口"""
    print("\n--- 测试统计接口 ---")
    
    try:
        response = requests.get(f"{BASE_URL}/test/stats")
        data = response.json()
        
        if response.status_code == 200:
            summary = data.get("summary", {})
            log_test("stats", True, "统计接口正常", {
                "total": summary.get("total_tests"),
                "passed": summary.get("passed_tests"),
                "failed": summary.get("failed_tests"),
                "pass_rate": summary.get("pass_rate")
            })
        else:
            log_test("stats", False, "获取统计失败")
    except Exception as e:
        log_test("stats", False, f"请求异常: {str(e)}")


def print_summary():
    """打印测试摘要"""
    print("\n" + "=" * 60)
    print("测试摘要")
    print("=" * 60)
    print(f"总测试数: {test_results['total']}")
    print(f"通过数: {test_results['passed']}")
    print(f"失败数: {test_results['failed']}")
    
    if test_results['total'] > 0:
        pass_rate = (test_results['passed'] / test_results['total']) * 100
        print(f"通过率: {pass_rate:.2f}%")
    
    print("=" * 60)
    
    if test_results['failed'] > 0:
        print("\n失败的测试:")
        for test in test_results['tests']:
            if not test['passed']:
                print(f"  - {test['name']}: {test['message']}")


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("文本数据清洗与分析工具 - 自动化测试")
    print("=" * 60)
    
    if not check_server_health():
        print("\n[ERROR] 服务器未运行")
        print("请先启动服务器: uvicorn test_api:app --reload")
        return
    
    print("\n[OK] 服务器连接成功\n")
    
    print("\n" + "=" * 60)
    print("1. DataReader 测试")
    print("=" * 60)
    test_upload_txt()
    test_upload_json()
    test_upload_invalid_format()
    test_upload_utf8_bom()
    
    print("\n" + "=" * 60)
    print("2. DataCleaner 测试")
    print("=" * 60)
    test_clean_special_chars()
    test_clean_line_breaks()
    test_clean_lowercase()
    test_clean_whitespace()
    
    print("\n" + "=" * 60)
    print("3. FeatureExtractor 测试")
    print("=" * 60)
    test_extract_char_count()
    test_extract_word_count()
    test_extract_top_words()
    test_extract_stopwords()
    
    print("\n" + "=" * 60)
    print("4. ReportGenerator 测试")
    print("=" * 60)
    test_full_pipeline()
    test_report_generation()
    test_stats()
    
    print_summary()


if __name__ == "__main__":
    run_all_tests()
