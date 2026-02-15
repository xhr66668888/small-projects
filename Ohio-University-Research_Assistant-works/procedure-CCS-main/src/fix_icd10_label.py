import pandas as pd
import os

# 配置文件路径
TARGET_FILE = "/home/xuhaoran/桌面/procedure-CCS/output/icd10_procedure_hierarchy_5level_revised.csv"


def clean_label(text):
    """
    清理标签文本，去除重复内容

    策略：将文本拆分为单词，检查前半部分单词是否与后半部分相同
    例如：输入"A B C A B C" -> 拆分为['A','B','C','A','B','C']
    前半部分['A','B','C'] == 后半部分 -> 返回"A B C"
    如果不相同，保留原始文本
    """
    if not isinstance(text, str):
        return text

    # 分割文本为单词列表
    words = text.split()
    n = len(words)

    # 只有当单词数为偶数且大于等于2时才进行检查
    if n >= 2 and n % 2 == 0:
        mid = n // 2
        first_half = words[:mid]
        second_half = words[mid:]

        # 检查前后两部分是否相同
        if first_half == second_half:
            # 合并前半部分返回
            return ' '.join(first_half)

    # 如果不满足条件，返回原始文本
    return text


def main():
    print("开始清理ICD-10 L4_Label重复文本...")

    try:
        # 加载目标CSV文件
        df = pd.read_csv(TARGET_FILE, dtype=str)
        print(f"加载目标文件: {TARGET_FILE}，共 {len(df)} 行")

        # 应用清理函数到L4_Label列
        print("正在清理L4_Label列...")
        original_labels = df['L4_Label'].tolist()
        cleaned_labels = [clean_label(label) for label in original_labels]

        # 计算修复的行数
        fixed_count = sum(1 for orig, clean in zip(original_labels, cleaned_labels) if orig != clean)

        # 更新DataFrame
        df['L4_Label'] = cleaned_labels

        # 保存更新后的文件
        df.to_csv(TARGET_FILE, index=False)
        print(f"清理完成！共修复了 {fixed_count} 行重复文本")
        print(f"更新后的文件保存到: {TARGET_FILE}")

    except Exception as e:
        print(f"处理CSV文件时出错: {e}")


if __name__ == "__main__":
    main()
