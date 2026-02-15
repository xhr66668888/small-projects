import pandas as pd
import os
import sys
import json

# 添加icd9-master包路径到Python路径
sys.path.append('/home/xuhaoran/桌面/procedure-CCS/icd9-master')

# 导入icd9包
from icd9 import icd9Hierarchy, short_to_decimal, decimal_to_short
from icd9.conversions import short_to_parts, parts_to_short, parts_to_decimal, decimal_to_short

# 配置文件路径
TARGET_FILE = "/home/xuhaoran/桌面/procedure-CCS/output/icd9_procedure_hierarchy_5level_revised.csv"
OUTPUT_FILE = "/home/xuhaoran/桌面/procedure-CCS/output/icd9_procedure_hierarchy_5level_complete.csv"
LOCAL_DICTIONARY = "/home/xuhaoran/桌面/procedure-CCS/data/cms_icd9_desc_dictionary.txt"


def load_local_dictionary(dictionary_path):
    """
    加载本地ICD-9描述字典
    """
    local_desc_map = {}
    try:
        with open(dictionary_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    # 分割代码和描述（前4个字符是代码，后面是描述）
                    code = line[:4].strip()
                    desc = line[4:].strip()
                    local_desc_map[code] = desc
        print(f"成功加载本地字典，共 {len(local_desc_map)} 个条目")
    except Exception as e:
        print(f"加载本地字典出错: {e}")

    return local_desc_map


def build_icd9_description_map():
    """
    从icd9-master包构建ICD-9描述映射
    """
    desc_map = {}

    # 调试：检查icd9Hierarchy的结构
    print(f"icd9Hierarchy类型: {type(icd9Hierarchy)}")
    if isinstance(icd9Hierarchy, list):
        print(f"列表长度: {len(icd9Hierarchy)}")
        if len(icd9Hierarchy) > 0:
            print(f"第一个元素类型: {type(icd9Hierarchy[0])}")
            print(f"第一个元素内容: {icd9Hierarchy[0]}")

    # 处理列表结构
    if isinstance(icd9Hierarchy, list):
        for item in icd9Hierarchy:
            if isinstance(item, dict):
                # 检查item是否有code和description字段
                if 'code' in item and 'description' in item:
                    code = item['code']
                    description = item['description']
                    desc_map[code] = description

                    # 存储带点和不带点的两种格式
                    if '.' in code:
                        code_without_dot = code.replace('.', '')
                        desc_map[code_without_dot] = description
                # 或者检查是否有其他结构
                elif len(item) == 1:
                    # 可能是嵌套字典
                    for key, value in item.items():
                        if isinstance(value, dict) and 'description' in value:
                            code = key
                            description = value['description']
                            desc_map[code] = description

                            if '.' in code:
                                code_without_dot = code.replace('.', '')
                                desc_map[code_without_dot] = description
    # 处理字典结构（后备方案）
    elif isinstance(icd9Hierarchy, dict):
        for key, value in icd9Hierarchy.items():
            if isinstance(value, dict) and 'description' in value:
                code = key
                description = value['description']
                desc_map[code] = description

                if '.' in code:
                    code_without_dot = code.replace('.', '')
                    desc_map[code_without_dot] = description

    print(f"从icd9-master构建描述映射，共 {len(desc_map)} 个条目")
    return desc_map


def get_description_for_code(code, desc_map, local_desc_map):
    """
    为给定的代码获取描述信息
    使用多种匹配策略：
    1. 精确匹配（如011）
    2. 注入点（如01.1）
    3. 处理前导零（如1.1）
    """
    if not code:
        return None

    # 尝试1: 精确匹配
    if code in desc_map:
        return desc_map[code]

    # 尝试2: 本地字典精确匹配
    if code in local_desc_map:
        return local_desc_map[code]

    # 尝试3: 注入点（2位后）
    if len(code) == 3:
        dot_code = code[:2] + '.' + code[2]
        if dot_code in desc_map:
            return desc_map[dot_code]

        # 尝试4: 移除前导零后注入点
        stripped_code = code.lstrip('0')
        if len(stripped_code) == 2:
            dot_code_no_leading_zero = stripped_code[:1] + '.' + stripped_code[1]
            if dot_code_no_leading_zero in desc_map:
                return desc_map[dot_code_no_leading_zero]
        elif len(stripped_code) == 3:
            dot_code_no_leading_zero = stripped_code[:2] + '.' + stripped_code[2]
            if dot_code_no_leading_zero in desc_map:
                return desc_map[dot_code_no_leading_zero]

    # 尝试5: 本地字典注入点匹配
    if len(code) == 3:
        dot_code = code[:2] + '.' + code[2]
        if dot_code in local_desc_map:
            return local_desc_map[dot_code]

    # 尝试6: 简单本地字典匹配（前3位）
    if len(code) >= 3:
        short_code = code[:3]
        if short_code in local_desc_map:
            return local_desc_map[short_code]

    return None


def main():
    print("开始获取ICD-9 Level 4描述信息...")

    # 步骤1: 构建描述映射
    print("步骤1: 构建ICD-9描述映射...")
    desc_map = build_icd9_description_map()
    local_desc_map = load_local_dictionary(LOCAL_DICTIONARY)

    # 步骤2: 加载并更新CSV
    print("\n步骤2: 加载并更新CSV文件...")
    try:
        df = pd.read_csv(TARGET_FILE, dtype=str)
        print(f"加载目标文件: {TARGET_FILE}，共 {len(df)} 行")

        # 统计需要更新的行数
        initial_generic_count = sum(1 for label in df['L4_Label'].tolist() if 'Category' in str(label))
        print(f"初始状态下，有 {initial_generic_count} 行使用通用标签")

        # 更新L4_Label列
        updated_count = 0
        not_found_count = 0

        for index, row in df.iterrows():
            l4_code = row['L4_Code']
            current_label = row['L4_Label']

            # 如果当前标签是通用标签（包含'Category'），尝试更新
            if 'Category' in str(current_label):
                description = get_description_for_code(l4_code, desc_map, local_desc_map)

                if description:
                    df.at[index, 'L4_Label'] = description
                    updated_count += 1
                    # 打印一些示例
                    if updated_count <= 10:
                        print(f"更新: L4_Code={l4_code} -> 新标签={description}")
                else:
                    not_found_count += 1

        # 步骤3: 保存更新后的文件
        df.to_csv(OUTPUT_FILE, index=False)

        # 统计最终状态
        final_generic_count = sum(1 for label in df['L4_Label'].tolist() if 'Category' in str(label))

        print("\n步骤3: 保存完成！")
        print(f"更新后的文件保存到: {OUTPUT_FILE}")
        print(f"\n更新统计:")
        print(f"  尝试更新: {initial_generic_count} 行")
        print(f"  成功更新: {updated_count} 行")
        print(f"  未找到描述: {not_found_count} 行")
        print(f"  最终通用标签行数: {final_generic_count}")

    except Exception as e:
        print(f"处理CSV文件时出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()