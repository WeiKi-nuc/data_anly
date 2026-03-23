"""
自动化测试脚本
用于测试 FastAPI 测试接口的所有功能
"""

import requests
import json
import os
import time
import time

BASE_URL = "http://localhost:8000"
TEST_DATA_DIR = "./test_data"

# 测试结果统计
test_results = {
    "passed": 0,
    "failed": 0,
    "total": 0,
    "details": []
}


def print_separator():
    print("=" * 80)


def print_test_result(test_name, passed, message=""):
    test_results["total"] += 1
    if passed:
        test_results["passed"] += 1
        status = "PASS"
        status_color = "\033[92m[+]\033[0m"  # Green indicator
    else:
        test_results["failed"] += 1
        status = "FAIL"
        status_color = "\033[91m[-]\033[0m"  # Red indicator

    print(f"{status_color} {status}: {test_name}")
    if message:
        print(f"   {message}")
    test_results["details"].append({
        "test_name": test_name,
        "passed": passed,
        "message": message
    })


def test_upload():
    """测试文件上传"""
    print_separator()
    print("Testing: 测试文件上传功能")
    print_separator()

    test_files = [
        "sample_en.txt", "sample_cn.txt", "sample_mixed.json", "sample_utf8_bom.txt"
    ]

    for filename in test_files:
        filepath = os.path.join(TEST_DATA_DIR, filename)
        if os.path.exists(filepath):
            with open(filepath, "rb") as f:
                files = {"file": (filename, f)}
                try:
                    response = requests.post(f"{BASE_URL}/test/upload", files=files)
                    if response.status_code == 200:
                        data = response.json()
                        print_test_result(
                            f"上传文件 {filename}",
                            True,
                            f"编码: {data['data']['detected_encoding']}, 大小: {data['data']['content_length']} 字符"
                        )
                    else:
                        print_test_result(f"上传文件 {filename}", False, f"状态码: {response.status_code}")
                except Exception as e:
                    print_test_result(f"上传文件 {filename}", False, f"异常: {str(e)}")
        else:
            print_test_result(f"上传文件 {filename}", False, "文件不存在")

    # 测试不支持的文件类型
    try:
        with open(__file__, "rb") as f:  # 上传 Python 文件（应被拒绝）
            files = {"file": ("test.exe", f)}
            response = requests.post(f"{BASE_URL}/test/upload", files=files)
            if response.status_code == 400:
                print_test_result("拒绝不支持的文件类型", True, "正确拒绝了 .exe 文件")
            else:
                print_test_result("拒绝不支持的文件类型", False, f"状态码: {response.status_code}, 应返回400")
    except Exception as e:
        print_test_result("拒绝不支持的文件类型", False, f"异常: {str(e)}")


def test_clean():
    """测试数据清洗"""
    print_separator()
    print("Testing: 测试数据清洗功能")
    print_separator()

    test_cases = [
        ("正常文本清洗", "Hello WORLD! This is a TEST 123!@#$"),
        ("特殊字符过滤", "Special!@#$%^&*() chars 中文测试"),
        ("换行符统一", "Line1\r\nLine2\rLine3\nLine4"),
        ("小写转换", "UPPER CASE to lower case")
    ]

    for test_name, content in test_cases:
        try:
            response = requests.post(
                f"{BASE_URL}/test/clean",
                json={"content": content}
            )
            if response.status_code == 200:
                data = response.json()
                cleaned = data["data"]["cleaned_content"]
                print_test_result(test_name, True, f"清洗后: {cleaned[:50]}...")
            else:
                print_test_result(test_name, False, f"状态码: {response.status_code}")
        except Exception as e:
            print_test_result(test_name, False, f"异常: {str(e)}")


def test_extract():
    """测试特征提取"""
    print_separator()
    print("Testing: 测试特征提取功能")
    print_separator()

    test_texts = [
        ("英文文本特征提取", "The quick brown fox jumps over the lazy dog. The dog was not lazy.", 10),
        ("中英文混合提取", "中文 English 测试 中文 测试 English text", 10),
        ("空文本处理", "", 5)
    ]

    for test_name, content, top_n in test_texts:
        try:
            response = requests.post(
                f"{BASE_URL}/test/extract",
                json={"content": content, "top_n": top_n}
            )
            if response.status_code == 200:
                data = response.json()
                features = data["data"]["features"]
                print_test_result(
                    test_name,
                    True,
                    f"字符数: {features['char_count']}, 单词数: {features['word_count']}"
                )
            else:
                print_test_result(test_name, False, f"状态码: {response.status_code}")
        except Exception as e:
            print_test_result(test_name, False, f"异常: {str(e)}")


def test_full_pipeline():
    """测试完整流程"""
    print_separator()
    print("Testing: 测试完整处理流程")
    print_separator()

    test_files = ["sample_en.txt", "sample_cn.txt", "sample_mixed.json"]

    for filename in test_files:
        filepath = os.path.join(TEST_DATA_DIR, filename)
        if os.path.exists(filepath):
            with open(filepath, "rb") as f:
                files = {"file": (filename, f)}
                try:
                    response = requests.post(f"{BASE_URL}/test/full-process", files=files)
                    if response.status_code == 200:
                        data = response.json()
                        print_test_result(
                            f"完整流程测试 {filename}",
                            True,
                            f"报告: {data['data']['report_name']}"
                        )
                        # 测试获取报告
                        report_name = data["data"]["report_name"]
                        report_response = requests.get(f"{BASE_URL}/test/report/{report_name}")
                        if report_response.status_code == 200:
                            print_test_result(f"获取报告 {report_name}", True, "报告获取成功")
                        else:
                            print_test_result(f"获取报告 {report_name}", False, f"状态码: {report_response.status_code}")
                    else:
                        print_test_result(f"完整流程测试 {filename}", False, f"状态码: {response.status_code}")
                except Exception as e:
                    print_test_result(f"完整流程测试 {filename}", False, f"异常: {str(e)}")
        else:
            print_test_result(f"完整流程测试 {filename}", False, "文件不存在")


def test_clean_file():
    """测试文件清洗"""
    print_separator()
    print("Testing: 测试文件清洗功能")
    print_separator()

    test_files = ["sample_special.txt", "sample_en.txt"]

    for filename in test_files:
        filepath = os.path.join(TEST_DATA_DIR, filename)
        if os.path.exists(filepath):
            with open(filepath, "rb") as f:
                files = {"file": (filename, f)}
                try:
                    response = requests.post(f"{BASE_URL}/test/clean-file", files=files)
                    if response.status_code == 200:
                        data = response.json()
                        print_test_result(
                            f"文件清洗 {filename}",
                            True,
                            f"原大小: {data['data']['original_length']} -> 清洗后: {data['data']['cleaned_length']}"
                        )
                    else:
                        print_test_result(f"文件清洗 {filename}", False, f"状态码: {response.status_code}")
                except Exception as e:
                    print_test_result(f"文件清洗 {filename}", False, f"异常: {str(e)}")
        else:
            print_test_result(f"文件清洗 {filename}", False, "文件不存在")


def test_extract_file():
    """测试文件特征提取"""
    print_separator()
    print("Testing: 测试文件特征提取功能")
    print_separator()

    test_files = ["sample_en.txt", "sample_cn.txt"]

    for filename in test_files:
        filepath = os.path.join(TEST_DATA_DIR, filename)
        if os.path.exists(filepath):
            with open(filepath, "rb") as f:
                files = {"file": (filename, f)}
                try:
                    response = requests.post(f"{BASE_URL}/test/extract-file", files=files)
                    if response.status_code == 200:
                        data = response.json()
                        features = data["data"]["features"]
                        print_test_result(
                            f"文件特征提取 {filename}",
                            True,
                            f"字符数: {features['char_count']}, 单词数: {features['word_count']}"
                        )
                    else:
                        print_test_result(f"文件特征提取 {filename}", False, f"状态码: {response.status_code}")
                except Exception as e:
                    print_test_result(f"文件特征提取 {filename}", False, f"异常: {str(e)}")
        else:
            print_test_result(f"文件特征提取 {filename}", False, "文件不存在")


def test_stats():
    """测试统计信息获取"""
    print_separator()
    print("Testing: 测试统计信息接口")
    print_separator()

    try:
        response = requests.get(f"{BASE_URL}/test/stats")
        if response.status_code == 200:
            data = response.json()
            print_test_result(
                "获取测试统计",
                True,
                f"总测试数: {data['data']['total_tests']}"
            )
        else:
            print_test_result("获取测试统计", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_test_result("获取测试统计", False, f"异常: {str(e)}")


def reset_stats():
    """重置测试统计"""
    print_separator()
    print("Testing: 测试重置统计接口")
    print_separator()

    try:
        response = requests.post(f"{BASE_URL}/test/reset")
        if response.status_code == 200:
            print_test_result("重置测试统计", True)
        else:
            print_test_result("重置测试统计", False, f"状态码: {response.status_code}")
    except Exception as e:
        print_test_result("重置测试统计", False, f"异常: {str(e)}")


def generate_test_report():
    """生成测试报告"""
    print_separator()
    print("生成测试报告")
    print_separator()

    timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())

    report_content = [
        "# 自动化测试报告",
        "",
        f"**测试时间**: {timestamp}",
        "",
        "## 测试统计",
        "",
        "| 指标 | 数值 |",
        "|------|------|",
        f"| 总测试数 | {test_results['total']} |",
        f"| 通过 | {test_results['passed']} |",
        f"| 失败 | {test_results['failed']} |",
        f"| 通过率 | {test_results['passed']/test_results['total']*100:.1f}% |",
        "",
        "## 详细测试结果",
        "",
        "| 测试名称 | 结果 | 消息 |",
        "|---------|------|------|"
    ]

    for detail in test_results["details"]:
        status = "✅ 通过" if detail["passed"] else "❌ 失败"
        report_content.append(f"| {detail['test_name']} | {status} | {detail['message']} |")

    report_content.extend([
        "",
        "---",
        "",
        "*本报告由自动化测试脚本自动生成*"
    ])

    # 保存报告
    report_path = "./test_reports/test_summary.md"
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_content))

    print(f"\n测试报告已保存至: {report_path}")
    print(f"\n\033[1;34m测试总结: {test_results['passed']}/{test_results['total']} 测试通过 ({test_results['passed']/test_results['total']*100:.1f}%)\033[0m")


def wait_for_server():
    """等待服务器启动"""
    print("等待服务器启动...")
    for i in range(30):
        try:
            response = requests.get(f"{BASE_URL}/docs")
            if response.status_code == 200:
                print("服务器已启动!")
                return True
        except:
            time.sleep(1)
    print("服务器启动超时!")
    return False


def run_all_tests():
    """运行所有测试"""
    print("=" * 80)
    print("文本分析工具自动化测试脚本")
    print("=" * 80)

    # 等待服务器
    if not wait_for_server():
        print("无法连接到服务器，请确保服务器已启动")
        return

    # 运行测试
    reset_stats()
    test_upload()
    test_clean()
    test_extract()
    test_clean_file()
    test_extract_file()
    test_full_pipeline()
    test_stats()

    # 生成报告
    generate_test_report()

    print_separator()
    print("测试完成!")
    print_separator()


if __name__ == "__main__":
    run_all_tests()
