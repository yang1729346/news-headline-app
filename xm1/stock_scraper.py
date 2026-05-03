我来帮你写一个Python代码来抓取东方财富网上铜陵有色和隆基绿能的最新行情数据。

```python
import requests
import pandas as pd
from datetime import datetime
import time


def get_stock_data(stock_code):
    """
    从东方财富获取股票实时数据
    stock_code: 股票代码，如 '000630'（铜陵有色），'601012'（隆基绿能）
    """
    # 东方财富API接口
    url = f"http://push2.eastmoney.com/api/qt/stock/get"

    params = {
        'secid': f"0.{stock_code}" if stock_code.startswith('0') else f"1.{stock_code}",
        'fields': 'f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f55,f57,f58,f60,f84,f85,f86,f169,f170',
        'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
        'invt': '2',
        'fltt': '2',
        'cb': 'jQuery112406115645125615678_1687855424970',
        '_': str(int(time.time() * 1000))
    }

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Referer': 'http://quote.eastmoney.com/'
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()

        # 解析JSON数据
        data_str = response.text
        # 去除回调函数包装
        if 'jQuery' in data_str:
            start_idx = data_str.find('(') + 1
            end_idx = data_str.rfind(')')
            data_str = data_str[start_idx:end_idx]

        import json
        data = json.loads(data_str)

        if data.get('rc') == 0 and 'data' in data:
            stock_info = data['data']
            return parse_stock_info(stock_info, stock_code)
        else:
            print(f"获取股票 {stock_code} 数据失败")
            return None

    except Exception as e:
        print(f"获取股票 {stock_code} 数据时出错: {e}")
        return None


def parse_stock_info(stock_info, stock_code):
    """解析股票信息"""
    # 字段映射
    field_mapping = {
        'f43': '最新价',  # 最新价
        'f44': '最高价',  # 最高
        'f45': '最低价',  # 最低
        'f46': '今开',  # 今开
        'f47': '成交量',  # 成交量（手）
        'f48': '成交额',  # 成交额（元）
        'f49': '换手率',  # 换手率
        'f50': '市盈率',  # 市盈率
        'f51': '振幅',  # 振幅
        'f52': '涨跌额',  # 涨跌额
        'f55': '涨跌幅',  # 涨跌幅
        'f57': '股票代码',  # 股票代码
        'f58': '股票名称',  # 股票名称
        'f60': '昨收',  # 昨收
        'f84': '总市值',  # 总市值
        'f85': '流通市值',  # 流通市值
        'f86': '总股本',  # 总股本
        'f169': '涨跌',  # 涨跌
        'f170': '52周最高'  # 52周最高
    }

    result = {}
    for field, name in field_mapping.items():
        value = stock_info.get(field)
        if value is not None:
            # 处理价格相关字段（除以100）
            if field in ['f43', 'f44', 'f45', 'f46', 'f60']:
                result[name] = round(value / 100, 2)
            # 处理百分比字段
            elif field in ['f49', 'f51', 'f55']:
                result[name] = round(value / 100, 2)
            # 处理成交量（转换为万手）
            elif field == 'f47':
                result[name] = f"{value / 10000:.2f}万手"
            # 处理成交额（转换为亿元）
            elif field == 'f48':
                result[name] = f"{value / 100000000:.2f}亿元"
            # 处理市值（转换为亿元）
            elif field in ['f84', 'f85']:
                result[name] = f"{value / 100000000:.2f}亿元"
            else:
                result[name] = value

    # 添加时间戳
    result['更新时间'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    result['股票代码'] = stock_code

    return result


def get_stock_name(stock_code):
    """获取股票名称"""
    stock_names = {
        '000630': '铜陵有色',
        '601012': '隆基绿能'
    }
    return stock_names.get(stock_code, f"未知股票({stock_code})")


def main():
    """主函数"""
    # 要查询的股票代码
    stock_codes = ['000630', '601012']  # 铜陵有色, 隆基绿能

    print("=" * 80)
    print("东方财富股票行情数据抓取")
    print("=" * 80)

    all_data = []

    for code in stock_codes:
        print(f"\n正在获取 {get_stock_name(code)}({code}) 的数据...")

        stock_data = get_stock_data(code)

        if stock_data:
            all_data.append(stock_data)

            print(f"✓ {get_stock_name(code)} 数据获取成功")
            print("-" * 60)

            # 显示关键信息
            key_fields = ['股票名称', '最新价', '涨跌幅', '涨跌额', '成交量', '成交额',
                          '最高价', '最低价', '今开', '昨收', '换手率', '总市值', '更新时间']

            for field in key_fields:
                if field in stock_data:
                    print(f"{field}: {stock_data[field]}")

            print("-" * 60)
        else:
            print(f"✗ {get_stock_name(code)} 数据获取失败")

    # 保存到Excel文件
    if all_data:
        try:
            df = pd.DataFrame(all_data)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'stock_data_{timestamp}.xlsx'
            df.to_excel(filename, index=False)
            print(f"\n✓ 数据已保存到: {filename}")

            # 显示数据摘要
            print("\n" + "=" * 80)
            print("数据摘要:")
            print("=" * 80)
            print(df[['股票名称', '最新价', '涨跌幅', '成交量', '成交额', '总市值', '更新时间']].to_string(index=False))

        except Exception as e:
            print(f"保存数据时出错: {e}")

    print("\n" + "=" * 80)
    print("数据抓取完成!")
    print("=" * 80)


if __name__ == "__main__":
    main()
```

## 代码功能说明：

### 1. **主要功能**
- 抓取铜陵有色（000630）和隆基绿能（601012）的实时行情数据
- 包括：最新价、涨跌幅、成交量、成交额、市值等关键指标
- 自动保存到Excel文件

### 2. **安装依赖**
运行前需要安装以下库：
```bash
pip
install
requests
pandas
openpyxl
```

### 3. **使用方法**
1.
将代码保存为
`stock_scraper.py`
2.
运行：`python
stock_scraper.py
`
3.
数据会自动保存为
`stock_data_YYYYMMDD_HHMMSS.xlsx`

### 4. **数据字段说明**
- ** 最新价 **：当前股价
- ** 涨跌幅 **：今日涨跌百分比
- ** 成交量 **：今日成交手数
- ** 成交额 **：今日成交金额
- ** 总市值 **：公司总市值
- ** 市盈率 **：PE比率
- ** 换手率 **：股票换手率

### 5. **注意事项**
- 东方财富API有访问频率限制，请勿频繁请求
- 股市交易时间（9: 30 - 15:00）数据最准确
- 非交易时间显示的是收盘数据

### 6. **扩展功能**
你可以修改
`stock_codes`
列表添加更多股票：
```python
stock_codes = ['000630', '601012', '000001', '600519']  # 添加平安银行、茅台等
```

