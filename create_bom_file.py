#!/usr/bin/env python3
"""创建 UTF-8-BOM 编码的测试文件"""

content = """UTF-8 BOM Test File
This file has UTF-8 BOM encoding.
中文测试内容。
End of file.
"""

# 写入 UTF-8-BOM 编码的文件
with open('test_data/sample_utf8_bom.txt', 'w', encoding='utf-8-sig') as f:
    f.write(content)

print("UTF-8-BOM 测试文件已创建: test_data/sample_utf8_bom.txt")
