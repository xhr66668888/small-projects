import pandas as pd
import re
import os

# 配置文件路径
PATCH_FILE_1 = "/home/xuhaoran/桌面/procedure-CCS/39.2_Other shunt or vascular bypass_conceptDetails_1766412424007.csv"
PATCH_FILE_2 = "/home/xuhaoran/桌面/procedure-CCS/00-99.99_PROCEDURES_conceptDetails_1766412451803.csv"
TARGET_FILE = "/home/xuhaoran/桌面/procedure-CCS/output/icd9_procedure_hierarchy_5level_revised.csv"


def main():
    print("开始修复ICD-9 L4描述...")

    # 步骤1: 解析补丁文件
    patch_map = {}

    # 解析第一个补丁文件
    try:
        with open(PATCH_FILE_1, 'r', encoding='utf-8') as f:
            content = f.read()
            code = re.search(r"Code:,(.*?)\n", content).group(1).strip()
            preferred_name = re.search(r"Preferred Name:,(.*?)\n", content).group(1).strip()
            code_without_dot = code.replace('.', '')
            patch_map[code_without_dot] = preferred_name
            print(f"解析补丁文件1: {code_without_dot} -> {preferred_name}")
    except Exception as e:
        print(f"解析补丁文件1出错: {e}")

    # 解析第二个补丁文件
    try:
        with open(PATCH_FILE_2, 'r', encoding='utf-8') as f:
            content = f.read()
            code = re.search(r"Code:,(.*?)\n", content).group(1).strip()
            preferred_name = re.search(r"Preferred Name:,(.*?)\n", content).group(1).strip()
            code_without_dot = code.replace('.', '')
            patch_map[code_without_dot] = preferred_name
            print(f"解析补丁文件2: {code_without_dot} -> {preferred_name}")
    except Exception as e:
        print(f"解析补丁文件2出错: {e}")

    # 步骤2: 更新目标CSV文件
    try:
        df = pd.read_csv(TARGET_FILE, dtype=str)
        print(f"加载目标文件: {TARGET_FILE}，共 {len(df)} 行")

        # 更新L4_Label
        updated_count = 0
        for index, row in df.iterrows():
            l4_code = row['L4_Code']
            if l4_code in patch_map:
                old_label = row['L4_Label']
                new_label = patch_map[l4_code]
                df.at[index, 'L4_Label'] = new_label
                updated_count += 1
                print(f"更新行 {index}: L4_Code={l4_code}, 旧标签={old_label}, 新标签={new_label}")

        # 确保392被正确映射
        if '392' in patch_map:
            print(f"自我校正: 确保392映射到 {patch_map['392']}")

        # 步骤3: 保存更新后的文件
        df.to_csv(TARGET_FILE, index=False)
        print(f"\n修复完成！共更新了 {updated_count} 行")
        print(f"更新后的文件保存到: {TARGET_FILE}")

    except Exception as e:
        print(f"处理CSV文件时出错: {e}")


if __name__ == "__main__":
    main()