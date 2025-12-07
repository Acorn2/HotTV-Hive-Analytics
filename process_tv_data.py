#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据处理脚本
功能：从tv表读取数据，生成tv_actor和tv_tags统计表的数据

使用方法:
    python process_tv_data.py [--host HOST] [--user USER] [--password PASSWORD] [--database DATABASE] [--no-update]

参数说明:
    --host: 数据库主机地址 (默认: localhost)
    --user: 数据库用户名 (默认: root)
    --password: 数据库密码 (默认: root)
    --database: 数据库名 (默认: py_tv)
    --no-update: 不更新已存在的记录，直接覆盖 (默认: 更新/累加)

示例:
    python process_tv_data.py
    python process_tv_data.py --host 127.0.0.1 --user root --password mypass --database py_tv
    python process_tv_data.py --no-update  # 不累加，直接替换
"""

import sys
import argparse
from modules.data_processor import DataProcessor, process_tv_data


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='从tv表读取数据，生成tv_actor和tv_tags统计表的数据',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s                                    # 使用默认配置
  %(prog)s --host 127.0.0.1 --user root      # 指定主机和用户
  %(prog)s --no-update                        # 不累加计数，直接覆盖
        """
    )
    
    parser.add_argument(
        '--host',
        type=str,
        default='localhost',
        help='数据库主机地址 (默认: localhost)'
    )
    
    parser.add_argument(
        '--user',
        type=str,
        default='root',
        help='数据库用户名 (默认: root)'
    )
    
    parser.add_argument(
        '--password',
        type=str,
        default='root',
        help='数据库密码 (默认: root)'
    )
    
    parser.add_argument(
        '--database',
        type=str,
        default='py_tv',
        help='数据库名 (默认: py_tv)'
    )
    
    parser.add_argument(
        '--no-update',
        action='store_true',
        help='不更新已存在的记录（不使用累加计数）'
    )
    
    args = parser.parse_args()
    
    # 显示配置信息
    print("=" * 70)
    print("数据处理脚本 - 从tv表生成统计表数据")
    print("=" * 70)
    print(f"数据库配置:")
    print(f"  主机: {args.host}")
    print(f"  用户: {args.user}")
    print(f"  数据库: {args.database}")
    print(f"  更新模式: {'覆盖' if args.no_update else '累加'}")
    print("=" * 70)
    print()
    
    # 执行处理
    try:
        process_tv_data(
            host=args.host,
            user=args.user,
            password=args.password,
            database=args.database,
            update_existing=not args.no_update
        )
        print("\n✓ 脚本执行完成！")
        return 0
    except KeyboardInterrupt:
        print("\n\n✗ 用户中断操作")
        return 1
    except Exception as e:
        print(f"\n✗ 执行错误: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())

