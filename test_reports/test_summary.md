# 自动化测试报告

**测试时间**: 2026-03-24 07:36:22

## 测试统计

| 指标 | 数值 |
|------|------|
| 总测试数 | 24 |
| 通过 | 24 |
| 失败 | 0 |
| 通过率 | 100.0% |

## 详细测试结果

| 测试名称 | 结果 | 消息 |
|---------|------|------|
| 重置测试统计 | ✅ 通过 |  |
| 上传文件 sample_en.txt | ✅ 通过 | 编码: utf-8, 大小: 363 字符 |
| 上传文件 sample_cn.txt | ✅ 通过 | 编码: utf-8, 大小: 87 字符 |
| 上传文件 sample_mixed.json | ✅ 通过 | 编码: utf-8, 大小: 257 字符 |
| 上传文件 sample_utf8_bom.txt | ✅ 通过 | 编码: utf-8-sig, 大小: 75 字符 |
| 拒绝不支持的文件类型 | ✅ 通过 | 正确拒绝了 .exe 文件 |
| 正常文本清洗 | ✅ 通过 | 清洗后: hello world this is a test 123... |
| 特殊字符过滤 | ✅ 通过 | 清洗后: special chars 中文测试... |
| 换行符统一 | ✅ 通过 | 清洗后: line1
line2
line3
line4... |
| 小写转换 | ✅ 通过 | 清洗后: upper case to lower case... |
| 英文文本特征提取 | ✅ 通过 | 字符数: 66, 单词数: 14 |
| 中英文混合提取 | ✅ 通过 | 字符数: 32, 单词数: 7 |
| 空文本处理 | ✅ 通过 | 字符数: 0, 单词数: 0 |
| 文件清洗 sample_special.txt | ✅ 通过 | 原大小: 187 -> 清洗后: 141 |
| 文件清洗 sample_en.txt | ✅ 通过 | 原大小: 363 -> 清洗后: 347 |
| 文件特征提取 sample_en.txt | ✅ 通过 | 字符数: 363, 单词数: 53 |
| 文件特征提取 sample_cn.txt | ✅ 通过 | 字符数: 87, 单词数: 1 |
| 完整流程测试 sample_en.txt | ✅ 通过 | 报告: sample_en_analysis.md |
| 获取报告 sample_en_analysis.md | ✅ 通过 | 报告获取成功 |
| 完整流程测试 sample_cn.txt | ✅ 通过 | 报告: sample_cn_analysis.md |
| 获取报告 sample_cn_analysis.md | ✅ 通过 | 报告获取成功 |
| 完整流程测试 sample_mixed.json | ✅ 通过 | 报告: sample_mixed_analysis.md |
| 获取报告 sample_mixed_analysis.md | ✅ 通过 | 报告获取成功 |
| 获取测试统计 | ✅ 通过 | 总测试数: 19 |

---

*本报告由自动化测试脚本自动生成*