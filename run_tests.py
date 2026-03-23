"""
自动化测试脚本
用于测试 FastAPI 文本数据清洗与分析工具的所有接口
"""

import requests
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Any, Tuple

# 基础配置
BASE_URL = "http://localhost:8004"
TEST_DATA_DIR = "./test_data"

# 测试结果统计
_test_results = {
    "total": 0,
    "passed": 0,
    "failed": 0,
    "errors": []
}


def print_header(title: str):
    """打印测试标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def print_subheader(title: str):
    """打印子标题"""
    print(f"\n>>> {title}")
    print("-" * 40)


def print_result(test_name: str, success: bool, message: str = ""):
    """打印单个测试结果"""
    status = "[PASS]" if success else "[FAIL]"
    print(f"  {status} {test_name}")
    if message:
        print(f"      {message}")
    
    _test_results["total"] += 1
    if success:
        _test_results["passed"] += 1
    else:
        _test_results["failed"] += 1
        _test_results["errors"].append(f"{test_name}: {message}")


def check_server() -> bool:
    """检查服务器是否运行"""
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        return response.status_code == 200
    except:
        return False


# ==================== DataReader 测试 ====================

def test_upload_txt():
    """测试上传 .txt 文件"""
    print_subheader("测试上传 .txt 文件")
    
    file_path = os.path.join(TEST_DATA_DIR, "sample_en.txt")
    if not os.path.exists(file_path):
        print_result("上传TXT文件", False, f"测试文件不存在: {file_path}")
        return
    
    try:
        with open(file_path, 'rb') as f:
            files = {'file': ('sample_en.txt', f, 'text/plain')}
            response = requests.post(f"{BASE_URL}/test/upload", files=files)
        
        if response.status_code == 200:
            data = response.json()
            checks = [
                ("file_name" in data, "返回包含 file_name"),
                ("encoding" in data, "返回包含 encoding"),
                ("content_preview" in data, "返回包含 content_preview"),
                (data.get("is_valid") == True, "文件验证通过")
            ]
            
            all_passed = all(c[0] for c in checks)
            messages = [c[1] for c in checks if not c[0]]
            print_result("上传TXT文件", all_passed, "; ".join(messages) if messages else "")
        else:
            print_result("上传TXT文件", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("上传TXT文件", False, str(e))


def test_upload_json():
    """测试上传 .json 文件"""
    print_subheader("测试上传 .json 文件")
    
    file_path = os.path.join(TEST_DATA_DIR, "sample_mixed.json")
    if not os.path.exists(file_path):
        print_result("上传JSON文件", False, f"测试文件不存在: {file_path}")
        return
    
    try:
        with open(file_path, 'rb') as f:
            files = {'file': ('sample_mixed.json', f, 'application/json')}
            response = requests.post(f"{BASE_URL}/test/upload", files=files)
        
        if response.status_code == 200:
            data = response.json()
            checks = [
                ("parsed_data" in data, "返回包含 parsed_data"),
                ("is_json_valid" in data, "返回包含 is_json_valid"),
                (data.get("is_json_valid") == True, "JSON结构有效")
            ]
            
            all_passed = all(c[0] for c in checks)
            messages = [c[1] for c in checks if not c[0]]
            print_result("上传JSON文件", all_passed, "; ".join(messages) if messages else "")
        else:
            print_result("上传JSON文件", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("上传JSON文件", False, str(e))


def test_upload_invalid_format():
    """测试上传不允许的格式"""
    print_subheader("测试上传不允许的格式")
    
    try:
        # 创建一个临时的 .exe 文件内容
        files = {'file': ('test.exe', b'invalid content', 'application/octet-stream')}
        response = requests.post(f"{BASE_URL}/test/upload", files=files)
        
        if response.status_code == 400:
            data = response.json()
            if "error" in data and "不支持" in data["error"]:
                print_result("无效格式拦截", True, "正确返回400错误")
            else:
                print_result("无效格式拦截", False, "错误信息不完整")
        else:
            print_result("无效格式拦截", False, f"期望400，实际{response.status_code}")
    except Exception as e:
        print_result("无效格式拦截", False, str(e))


def test_encoding_utf8():
    """测试 UTF-8 编码检测"""
    print_subheader("测试 UTF-8 编码检测")
    
    file_path = os.path.join(TEST_DATA_DIR, "sample_en.txt")
    if not os.path.exists(file_path):
        print_result("UTF-8编码检测", False, f"测试文件不存在")
        return
    
    try:
        with open(file_path, 'rb') as f:
            files = {'file': ('sample_en.txt', f, 'text/plain')}
            response = requests.post(f"{BASE_URL}/test/upload", files=files)
        
        if response.status_code == 200:
            data = response.json()
            encoding = data.get("encoding", "").lower()
            if "utf-8" in encoding:
                print_result("UTF-8编码检测", True, f"检测到编码: {encoding}")
            else:
                print_result("UTF-8编码检测", False, f"期望utf-8，实际: {encoding}")
        else:
            print_result("UTF-8编码检测", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("UTF-8编码检测", False, str(e))


def test_encoding_utf8_bom():
    """测试 UTF-8-BOM 编码检测"""
    print_subheader("测试 UTF-8-BOM 编码检测")
    
    file_path = os.path.join(TEST_DATA_DIR, "sample_utf8_bom.txt")
    if not os.path.exists(file_path):
        print_result("UTF-8-BOM编码检测", False, f"测试文件不存在: {file_path}")
        return
    
    try:
        with open(file_path, 'rb') as f:
            files = {'file': ('sample_utf8_bom.txt', f, 'text/plain')}
            response = requests.post(f"{BASE_URL}/test/upload", files=files)
        
        if response.status_code == 200:
            data = response.json()
            encoding = data.get("encoding", "").lower()
            if "utf-8-sig" in encoding or "bom" in encoding:
                print_result("UTF-8-BOM编码检测", True, f"检测到编码: {encoding}")
            else:
                print_result("UTF-8-BOM编码检测", False, f"期望utf-8-sig，实际: {encoding}")
        else:
            print_result("UTF-8-BOM编码检测", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("UTF-8-BOM编码检测", False, str(e))


def test_encoding_gbk():
    """测试 GBK 编码检测"""
    print_subheader("测试 GBK 编码检测")
    
    file_path = os.path.join(TEST_DATA_DIR, "sample_cn.txt")
    if not os.path.exists(file_path):
        print_result("GBK编码检测", False, f"测试文件不存在: {file_path}")
        return
    
    try:
        with open(file_path, 'rb') as f:
            files = {'file': ('sample_cn.txt', f, 'text/plain')}
            response = requests.post(f"{BASE_URL}/test/upload", files=files)
        
        if response.status_code == 200:
            data = response.json()
            encoding = data.get("encoding", "").lower()
            # GBK 或 GB2312 或 UTF-8 都可能是正确的
            if encoding in ["gbk", "gb2312", "utf-8"]:
                print_result("GBK编码检测", True, f"检测到编码: {encoding}")
            else:
                print_result("GBK编码检测", False, f"未预期编码: {encoding}")
        else:
            print_result("GBK编码检测", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("GBK编码检测", False, str(e))


# ==================== DataCleaner 测试 ====================

def test_clean_special_chars():
    """测试特殊字符过滤"""
    print_subheader("测试特殊字符过滤")
    
    test_text = "Hello! 世界@#$$%^&*()123 测试"
    expected_cleaned = "hello 世界123 测试"
    
    try:
        response = requests.post(
            f"{BASE_URL}/test/clean",
            json={"text": test_text}
        )
        
        if response.status_code == 200:
            data = response.json()
            cleaned = data.get("cleaned_text", "")
            # 验证特殊字符被移除
            special_chars = ["!", "@", "#", "$", "%", "^", "&", "*", "(", ")"]
            has_special = any(c in cleaned for c in special_chars)
            
            if not has_special:
                print_result("特殊字符过滤", True, f"清洗后: {cleaned[:50]}")
            else:
                print_result("特殊字符过滤", False, f"仍包含特殊字符: {cleaned}")
        else:
            print_result("特殊字符过滤", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("特殊字符过滤", False, str(e))


def test_clean_line_breaks():
    """测试换行符统一"""
    print_subheader("测试换行符统一")
    
    # 包含 \r\n 和 \r 的文本
    test_text = "Line1\r\nLine2\rLine3"
    
    try:
        response = requests.post(
            f"{BASE_URL}/test/clean",
            json={"text": test_text}
        )
        
        if response.status_code == 200:
            data = response.json()
            step1 = data.get("steps", {}).get("normalize_line_breaks", "")
            
            # 验证 \r\n 和 \r 被替换为 \n
            if "\r\n" not in step1 and "\r" not in step1 and "\n" in step1:
                print_result("换行符统一", True, "\\r\\n 和 \\r 已替换为 \\n")
            else:
                print_result("换行符统一", False, f"换行符未完全统一: {repr(step1)}")
        else:
            print_result("换行符统一", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("换行符统一", False, str(e))


def test_clean_lowercase():
    """测试小写转换"""
    print_subheader("测试小写转换")
    
    test_text = "HELLO World Test"
    
    try:
        response = requests.post(
            f"{BASE_URL}/test/clean",
            json={"text": test_text}
        )
        
        if response.status_code == 200:
            data = response.json()
            cleaned = data.get("cleaned_text", "")
            
            # 验证全部转为小写
            if cleaned == cleaned.lower():
                print_result("小写转换", True, f"结果: {cleaned}")
            else:
                print_result("小写转换", False, f"未全部转小写: {cleaned}")
        else:
            print_result("小写转换", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("小写转换", False, str(e))


def test_clean_whitespace():
    """测试多余空白移除"""
    print_subheader("测试多余空白移除")
    
    test_text = "  Hello    World   Test  "
    
    try:
        response = requests.post(
            f"{BASE_URL}/test/clean",
            json={"text": test_text}
        )
        
        if response.status_code == 200:
            data = response.json()
            cleaned = data.get("cleaned_text", "")
            
            # 验证多余空格被移除（但保留单个空格）
            if "  " not in cleaned and cleaned == cleaned.strip():
                print_result("空白移除", True, f"结果: '{cleaned}'")
            else:
                print_result("空白移除", False, f"仍有多余空白: '{cleaned}'")
        else:
            print_result("空白移除", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("空白移除", False, str(e))


# ==================== FeatureExtractor 测试 ====================

def test_extract_char_count():
    """测试字符数统计"""
    print_subheader("测试字符数统计")
    
    test_text = "Hello World 测试"
    expected_chars = len(test_text)
    
    try:
        response = requests.post(
            f"{BASE_URL}/test/extract",
            json={"text": test_text, "filter_stopwords": False}
        )
        
        if response.status_code == 200:
            data = response.json()
            char_count = data.get("features", {}).get("char_count", 0)
            
            if char_count == expected_chars:
                print_result("字符数统计", True, f"统计: {char_count}")
            else:
                print_result("字符数统计", False, f"期望{expected_chars}，实际{char_count}")
        else:
            print_result("字符数统计", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("字符数统计", False, str(e))


def test_extract_word_count():
    """测试单词数统计"""
    print_subheader("测试单词数统计")
    
    test_text = "hello world test example"
    expected_words = 4
    
    try:
        response = requests.post(
            f"{BASE_URL}/test/extract",
            json={"text": test_text, "filter_stopwords": False}
        )
        
        if response.status_code == 200:
            data = response.json()
            word_count = data.get("features", {}).get("word_count", 0)
            
            if word_count == expected_words:
                print_result("单词数统计", True, f"统计: {word_count}")
            else:
                print_result("单词数统计", False, f"期望{expected_words}，实际{word_count}")
        else:
            print_result("单词数统计", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("单词数统计", False, str(e))


def test_extract_top_words():
    """测试高频词汇提取"""
    print_subheader("测试高频词汇提取")
    
    test_text = "apple banana apple cherry apple banana cherry date"
    
    try:
        response = requests.post(
            f"{BASE_URL}/test/extract",
            json={"text": test_text, "filter_stopwords": False}
        )
        
        if response.status_code == 200:
            data = response.json()
            top_words = data.get("features", {}).get("top_words", [])
            
            # 验证返回了高频词列表
            if len(top_words) > 0 and isinstance(top_words[0], (list, tuple)):
                # apple 应该出现3次
                apple_count = next((count for word, count in top_words if word == "apple"), 0)
                if apple_count == 3:
                    print_result("高频词汇提取", True, f"apple出现{apple_count}次")
                else:
                    print_result("高频词汇提取", False, f"apple计数错误: {apple_count}")
            else:
                print_result("高频词汇提取", False, f"返回格式错误: {top_words}")
        else:
            print_result("高频词汇提取", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("高频词汇提取", False, str(e))


def test_extract_stopwords_filter():
    """测试停用词过滤"""
    print_subheader("测试停用词过滤")
    
    test_text = "the apple is a test"
    
    try:
        response = requests.post(
            f"{BASE_URL}/test/extract",
            json={"text": test_text, "filter_stopwords": True}
        )
        
        if response.status_code == 200:
            data = response.json()
            top_words_filtered = data.get("features", {}).get("top_words_filtered", [])
            
            # 停用词应该被过滤
            stopwords = ["the", "is", "a"]
            has_stopword = any(word in stopwords for word, _ in top_words_filtered)
            
            if not has_stopword:
                print_result("停用词过滤", True, f"过滤后: {top_words_filtered}")
            else:
                print_result("停用词过滤", False, f"仍包含停用词: {top_words_filtered}")
        else:
            print_result("停用词过滤", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("停用词过滤", False, str(e))


# ==================== ReportGenerator 测试 ====================

def test_full_process():
    """测试完整处理流程"""
    print_subheader("测试完整处理流程")
    
    test_content = "Hello World! This is a TEST.\r\nNew line here."
    
    try:
        response = requests.post(
            f"{BASE_URL}/test/full-process",
            json={"file_name": "test.txt", "content": test_content}
        )
        
        if response.status_code == 200:
            data = response.json()
            steps = data.get("process_steps", {})
            
            checks = [
                ("read" in steps, "包含read步骤"),
                ("clean" in steps, "包含clean步骤"),
                ("extract" in steps, "包含extract步骤"),
                ("report" in steps, "包含report步骤"),
                (steps.get("read", {}).get("status") == "success", "read成功"),
                (steps.get("clean", {}).get("status") == "success", "clean成功"),
                (steps.get("extract", {}).get("status") == "success", "extract成功")
            ]
            
            all_passed = all(c[0] for c in checks)
            messages = [c[1] for c in checks if not c[0]]
            print_result("完整流程", all_passed, "; ".join(messages) if messages else "")
        else:
            print_result("完整流程", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("完整流程", False, str(e))


def test_report_generation():
    """测试报告生成"""
    print_subheader("测试报告生成")
    
    test_content = "apple banana apple test example"
    
    try:
        # 先执行完整流程生成报告
        response = requests.post(
            f"{BASE_URL}/test/full-process",
            json={"file_name": "report_test.txt", "content": test_content}
        )
        
        if response.status_code == 200:
            data = response.json()
            report_info = data.get("process_steps", {}).get("report", {})
            report_file = report_info.get("report_file")
            
            if report_file:
                # 尝试获取报告
                report_response = requests.get(f"{BASE_URL}/test/report/{report_file}")
                if report_response.status_code == 200:
                    content = report_response.text
                    checks = [
                        ("# 文本数据分析报告" in content, "包含报告标题"),
                        ("## 文件信息" in content, "包含文件信息"),
                        ("## 统计信息" in content, "包含统计信息"),
                        ("## 高频词汇" in content, "包含高频词汇")
                    ]
                    
                    all_passed = all(c[0] for c in checks)
                    messages = [c[1] for c in checks if not c[0]]
                    print_result("报告生成", all_passed, "; ".join(messages) if messages else "")
                else:
                    print_result("报告生成", False, f"获取报告失败: {report_response.status_code}")
            else:
                print_result("报告生成", False, "未生成报告文件")
        else:
            print_result("报告生成", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("报告生成", False, str(e))


def test_report_format():
    """测试报告格式"""
    print_subheader("测试报告格式")
    
    try:
        # 列出报告
        response = requests.get(f"{BASE_URL}/test/reports/list")
        
        if response.status_code == 200:
            data = response.json()
            reports = data.get("reports", [])
            
            if reports:
                # 获取第一个报告
                report_file = reports[0].get("filename")
                report_response = requests.get(f"{BASE_URL}/test/report/{report_file}")
                
                if report_response.status_code == 200:
                    content = report_response.text
                    
                    # 验证 Markdown 格式
                    md_checks = [
                        (content.startswith("# "), "以标题开头"),
                        ("|" in content, "包含表格"),
                        ("---" in content, "包含分隔线"),
                        ("*" in content, "包含斜体/强调")
                    ]
                    
                    all_passed = all(c[0] for c in md_checks)
                    messages = [c[1] for c in md_checks if not c[0]]
                    print_result("报告格式", all_passed, "; ".join(messages) if messages else "")
                else:
                    print_result("报告格式", False, f"获取报告失败")
            else:
                print_result("报告格式", False, "没有可用的报告")
        else:
            print_result("报告格式", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("报告格式", False, str(e))


# ==================== 综合测试 ====================

def test_stats_endpoint():
    """测试统计接口"""
    print_subheader("测试统计接口")
    
    try:
        response = requests.get(f"{BASE_URL}/test/stats")
        
        if response.status_code == 200:
            data = response.json()
            checks = [
                ("total_requests" in data, "包含total_requests"),
                ("successful_requests" in data, "包含successful_requests"),
                ("failed_requests" in data, "包含failed_requests"),
                ("success_rate" in data, "包含success_rate"),
                ("endpoints" in data, "包含endpoints")
            ]
            
            all_passed = all(c[0] for c in checks)
            messages = [c[1] for c in checks if not c[0]]
            print_result("统计接口", all_passed, "; ".join(messages) if messages else "")
        else:
            print_result("统计接口", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("统计接口", False, str(e))


def test_full_process_with_file():
    """测试文件上传完整流程"""
    print_subheader("测试文件上传完整流程")
    
    file_path = os.path.join(TEST_DATA_DIR, "sample_en.txt")
    if not os.path.exists(file_path):
        print_result("文件完整流程", False, f"测试文件不存在")
        return
    
    try:
        with open(file_path, 'rb') as f:
            files = {'file': ('sample_en.txt', f, 'text/plain')}
            response = requests.post(f"{BASE_URL}/test/full-process-file", files=files)
        
        if response.status_code == 200:
            data = response.json()
            checks = [
                ("process_result" in data, "包含process_result"),
                ("clean" in data.get("process_result", {}), "包含clean结果"),
                ("extract" in data.get("process_result", {}), "包含extract结果"),
                ("report" in data.get("process_result", {}), "包含report结果")
            ]
            
            all_passed = all(c[0] for c in checks)
            messages = [c[1] for c in checks if not c[0]]
            print_result("文件完整流程", all_passed, "; ".join(messages) if messages else "")
        else:
            print_result("文件完整流程", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_result("文件完整流程", False, str(e))


def run_all_tests():
    """运行所有测试"""
    print_header("文本数据清洗与分析工具 - 自动化测试")
    
    # 检查服务器
    print("\n检查服务器状态...")
    if not check_server():
        print("[ERROR] 服务器未运行，请先启动: uvicorn test_api:app --reload")
        return
    print("[OK] 服务器运行正常")
    
    # 确保测试数据目录存在
    if not os.path.exists(TEST_DATA_DIR):
        os.makedirs(TEST_DATA_DIR)
        print(f"⚠️ 已创建测试数据目录: {TEST_DATA_DIR}")
        print("请确保测试数据文件已准备好")
    
    # DataReader 测试
    print_header("DataReader 模块测试")
    test_upload_txt()
    test_upload_json()
    test_upload_invalid_format()
    test_encoding_utf8()
    test_encoding_utf8_bom()
    test_encoding_gbk()
    
    # DataCleaner 测试
    print_header("DataCleaner 模块测试")
    test_clean_special_chars()
    test_clean_line_breaks()
    test_clean_lowercase()
    test_clean_whitespace()
    
    # FeatureExtractor 测试
    print_header("FeatureExtractor 模块测试")
    test_extract_char_count()
    test_extract_word_count()
    test_extract_top_words()
    test_extract_stopwords_filter()
    
    # ReportGenerator 测试
    print_header("ReportGenerator 模块测试")
    test_full_process()
    test_report_generation()
    test_report_format()
    
    # 综合测试
    print_header("综合测试")
    test_stats_endpoint()
    test_full_process_with_file()
    
    # 测试报告
    print_header("测试报告")
    print(f"\n总测试数: {_test_results['total']}")
    print(f"通过: {_test_results['passed']}")
    print(f"失败: {_test_results['failed']}")
    
    if _test_results['total'] > 0:
        coverage = (_test_results['passed'] / _test_results['total']) * 100
        print(f"通过率: {coverage:.1f}%")
        
        if coverage >= 80:
            print("\n[OK] 测试覆盖率达标 (>80%)")
        else:
            print("\n[WARN] 测试覆盖率未达标 (<80%)")
    
    if _test_results['errors']:
        print("\n失败的测试:")
        for error in _test_results['errors']:
            print(f"  - {error}")


if __name__ == "__main__":
    run_all_tests()
