#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
N8N工作流多端口并发性能测试脚本

支持多个n8n实例的负载均衡测试

测试场景：
- 从webhook触发器开始：POST http://localhost:PORT/webhook/mss-webhook
- 支持多个n8n实例端口（如5678, 5679, 5680...）
- 采用轮询策略分发请求到不同端口

使用方法：
    # 使用3个n8n实例（端口5678, 5679, 5680）
    python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --concurrent 10 --requests 100

    # 可扩展性测试
    python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --scalability --chart
"""

import requests
import time
import json
import argparse
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from collections import defaultdict
import sys
import io
import platform
import psutil
import itertools

# Windows控制台编码修复
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 配置
DEFAULT_PORTS = [5678]  # 默认端口列表
WEBHOOK_PATH = "/webhook/mss-webhook"
MOCK_API_URL = "http://localhost:5000/api"

# 测试UUID
TEST_UUIDS = {
    "file_virus": "alert-1762433472-1eebac4119aa10",  # 文件/病毒检测流程
    "process_chain": "alert-e6332e26-79ab-41dc-801f-567480f98157"  # 进程链攻击流程
}


def get_system_info():
    """获取测试环境的系统信息"""
    try:
        cpu_freq = psutil.cpu_freq()
        mem = psutil.virtual_memory()

        return {
            "测试时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "操作系统": {
                "系统": platform.system(),
                "版本": platform.version(),
                "发行版": platform.release(),
                "架构": platform.machine(),
                "主机名": platform.node()
            },
            "CPU": {
                "处理器": platform.processor(),
                "物理核心": psutil.cpu_count(logical=False),
                "逻辑核心": psutil.cpu_count(logical=True),
                "当前频率(MHz)": cpu_freq.current if cpu_freq else "未知",
                "最大频率(MHz)": cpu_freq.max if cpu_freq else "未知"
            },
            "内存": {
                "总内存(GB)": round(mem.total / (1024**3), 2),
                "可用内存(GB)": round(mem.available / (1024**3), 2),
                "使用率(%)": mem.percent
            },
            "Python版本": sys.version.split()[0]
        }
    except Exception as e:
        return {
            "错误": f"无法获取系统信息: {str(e)}",
            "测试时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }


class MultiPortWorkflowTester:
    """支持多端口的N8N工作流并发测试器"""

    def __init__(self, ports=None, mock_api_url=MOCK_API_URL):
        """
        初始化测试器

        Args:
            ports: n8n端口列表，如 [5678, 5679, 5680]
            mock_api_url: Mock API URL
        """
        self.ports = ports or DEFAULT_PORTS
        self.webhook_urls = [f"http://localhost:{port}{WEBHOOK_PATH}" for port in self.ports]
        self.mock_api_url = mock_api_url
        self.results = []
        self.url_cycle = itertools.cycle(self.webhook_urls)  # 轮询迭代器

        # 统计每个端口的使用情况
        self.port_stats = {port: {"total": 0, "success": 0, "failed": 0} for port in self.ports}

    def get_next_webhook_url(self):
        """轮询获取下一个webhook URL"""
        return next(self.url_cycle)

    def send_webhook_request(self, uuid, request_id):
        """发送单个webhook请求并记录结果"""
        # 轮询选择端口
        webhook_url = self.get_next_webhook_url()
        port = int(webhook_url.split(':')[2].split('/')[0])

        payload = {
            "uuId": uuid
        }

        headers = {
            "Content-Type": "application/json"
        }

        start_time = time.time()
        result = {
            "request_id": request_id,
            "uuid": uuid,
            "port": port,  # 记录使用的端口
            "webhook_url": webhook_url,
            "start_time": start_time,
            "success": False,
            "response_time": 0,
            "status_code": None,
            "error": None,
            "response_data": None
        }

        try:
            response = requests.post(
                webhook_url,
                json=payload,
                headers=headers,
                timeout=120  # 2分钟超时
            )

            end_time = time.time()
            result["response_time"] = end_time - start_time
            result["status_code"] = response.status_code

            if response.status_code == 200:
                result["success"] = True
                self.port_stats[port]["success"] += 1
                try:
                    result["response_data"] = response.json()
                except:
                    result["response_data"] = response.text
            else:
                result["error"] = f"HTTP {response.status_code}: {response.text}"
                self.port_stats[port]["failed"] += 1

        except requests.exceptions.Timeout:
            end_time = time.time()
            result["response_time"] = end_time - start_time
            result["error"] = "Request timeout (>120s)"
            self.port_stats[port]["failed"] += 1

        except requests.exceptions.ConnectionError as e:
            end_time = time.time()
            result["response_time"] = end_time - start_time
            result["error"] = f"Connection error: {str(e)}"
            self.port_stats[port]["failed"] += 1

        except Exception as e:
            end_time = time.time()
            result["response_time"] = end_time - start_time
            result["error"] = f"Unexpected error: {str(e)}"
            self.port_stats[port]["failed"] += 1

        self.port_stats[port]["total"] += 1
        return result

    def check_servers_health(self):
        """检查服务器健康状态"""
        print("检查服务器状态...")
        print(f"配置的n8n端口: {self.ports}")
        print()

        # 检查Mock API服务器
        try:
            response = requests.get(f"{self.mock_api_url}/health", timeout=5)
            if response.status_code == 200:
                print(f"[OK] Mock API服务器运行正常 (http://localhost:5000)")
            else:
                print(f"[WARNING] Mock API服务器响应异常: HTTP {response.status_code}")
                return False
        except Exception as e:
            print(f"[ERROR] Mock API服务器无法访问: {str(e)}")
            return False

        # 检查每个N8N端口
        available_ports = []
        unavailable_ports = []

        for port in self.ports:
            webhook_url = f"http://localhost:{port}{WEBHOOK_PATH}"
            try:
                test_payload = {"uuId": "test-health-check"}
                response = requests.post(webhook_url, json=test_payload, timeout=10)
                print(f"[OK] N8N端口 {port} 可访问 (响应: HTTP {response.status_code})")
                available_ports.append(port)
            except Exception as e:
                print(f"[ERROR] N8N端口 {port} 无法访问: {str(e)}")
                unavailable_ports.append(port)

        print()

        if not available_ports:
            print("[ERROR] 没有可用的n8n端口!")
            return False

        if unavailable_ports:
            print(f"[WARNING] 以下端口不可用，将只使用可用端口: {unavailable_ports}")
            print(f"[INFO] 可用端口: {available_ports}")
            # 更新端口列表为只包含可用端口
            self.ports = available_ports
            self.webhook_urls = [f"http://localhost:{port}{WEBHOOK_PATH}" for port in self.ports]
            self.url_cycle = itertools.cycle(self.webhook_urls)
            self.port_stats = {port: {"total": 0, "success": 0, "failed": 0} for port in self.ports}
            print()

        return True

    def run_concurrent_test(self, concurrent_users, total_requests, uuid_scenario="file_virus"):
        """运行并发测试

        Args:
            concurrent_users: 并发用户数
            total_requests: 总请求数
            uuid_scenario: UUID场景 ("file_virus", "process_chain", "mixed")
        """
        print(f"\n{'='*70}")
        print(f"开始并发测试 (多端口模式)")
        print(f"{'='*70}")
        print(f"N8N端口数: {len(self.ports)} (端口: {self.ports})")
        print(f"并发数: {concurrent_users}")
        print(f"总请求数: {total_requests}")
        print(f"测试场景: {uuid_scenario}")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*70}\n")

        self.results = []
        # 重置端口统计
        self.port_stats = {port: {"total": 0, "success": 0, "failed": 0} for port in self.ports}

        # 准备UUID列表
        if uuid_scenario == "mixed":
            uuids = [TEST_UUIDS["file_virus"] if i % 2 == 0 else TEST_UUIDS["process_chain"]
                    for i in range(total_requests)]
        elif uuid_scenario == "process_chain":
            uuids = [TEST_UUIDS["process_chain"]] * total_requests
        else:  # file_virus
            uuids = [TEST_UUIDS["file_virus"]] * total_requests

        # 使用线程池执行并发请求
        start_time = time.time()

        with ThreadPoolExecutor(max_workers=concurrent_users) as executor:
            futures = []
            for i in range(total_requests):
                future = executor.submit(self.send_webhook_request, uuids[i], i + 1)
                futures.append(future)

            # 收集结果并显示进度
            completed = 0
            for future in as_completed(futures):
                result = future.result()
                self.results.append(result)
                completed += 1

                # 显示进度
                if completed % max(1, total_requests // 10) == 0 or completed == total_requests:
                    progress = (completed / total_requests) * 100
                    print(f"进度: {completed}/{total_requests} ({progress:.1f}%)")

        end_time = time.time()
        total_time = end_time - start_time

        # 分析结果
        self._analyze_results(total_time, concurrent_users)

        return self.results

    def _analyze_results(self, total_time, concurrent_users):
        """分析测试结果"""
        print(f"\n{'='*70}")
        print(f"测试结果分析")
        print(f"{'='*70}\n")

        # 显示测试环境信息摘要
        sys_info = get_system_info()
        print(f"测试环境:")
        print(f"  操作系统: {sys_info['操作系统']['系统']} {sys_info['操作系统']['发行版']}")
        print(f"  CPU: {sys_info['CPU']['物理核心']}核心/{sys_info['CPU']['逻辑核心']}线程 @ {sys_info['CPU']['当前频率(MHz)']}MHz")
        print(f"  内存: {sys_info['内存']['总内存(GB)']}GB (可用: {sys_info['内存']['可用内存(GB)']}GB)")
        print(f"  N8N实例数: {len(self.ports)} (端口: {self.ports})")
        print(f"  测试时间: {sys_info['测试时间']}")
        print()

        # 基本统计
        total_requests = len(self.results)
        successful = sum(1 for r in self.results if r["success"])
        failed = total_requests - successful
        success_rate = (successful / total_requests * 100) if total_requests > 0 else 0

        # 响应时间统计
        response_times = [r["response_time"] for r in self.results]
        successful_times = [r["response_time"] for r in self.results if r["success"]]

        print(f"基本指标:")
        print(f"  总请求数: {total_requests}")
        print(f"  成功数: {successful}")
        print(f"  失败数: {failed}")
        print(f"  成功率: {success_rate:.2f}%")
        print(f"  总耗时: {total_time:.2f}秒")
        print(f"  吞吐量: {total_requests / total_time:.2f} 请求/秒")
        print(f"  理论最大吞吐量: {len(self.ports)} * 2.43 = {len(self.ports) * 2.43:.2f} 请求/秒")
        print()

        if response_times:
            print(f"响应时间统计 (所有请求):")
            print(f"  最小值: {min(response_times):.3f}秒")
            print(f"  最大值: {max(response_times):.3f}秒")
            print(f"  平均值: {statistics.mean(response_times):.3f}秒")
            print(f"  中位数: {statistics.median(response_times):.3f}秒")
            if len(response_times) > 1:
                print(f"  标准差: {statistics.stdev(response_times):.3f}秒")

            # 百分位数
            sorted_times = sorted(response_times)
            p50 = sorted_times[int(len(sorted_times) * 0.50)]
            p95 = sorted_times[int(len(sorted_times) * 0.95)]
            p99 = sorted_times[int(len(sorted_times) * 0.99)]
            print(f"  P50: {p50:.3f}秒")
            print(f"  P95: {p95:.3f}秒")
            print(f"  P99: {p99:.3f}秒")
            print()

        if successful_times:
            print(f"成功请求响应时间:")
            print(f"  平均值: {statistics.mean(successful_times):.3f}秒")
            print(f"  中位数: {statistics.median(successful_times):.3f}秒")
            print()

        # 端口负载分布统计
        print(f"端口负载分布:")
        print(f"{'端口':<10} {'总请求':<10} {'成功':<10} {'失败':<10} {'成功率':<10}")
        print(f"{'-'*50}")
        for port in sorted(self.port_stats.keys()):
            stats = self.port_stats[port]
            port_success_rate = (stats['success'] / stats['total'] * 100) if stats['total'] > 0 else 0
            print(f"{port:<10} {stats['total']:<10} {stats['success']:<10} {stats['failed']:<10} {port_success_rate:.1f}%")
        print()

        # 错误分析
        if failed > 0:
            print(f"失败原因统计:")
            error_counts = defaultdict(int)
            for r in self.results:
                if not r["success"] and r["error"]:
                    # 简化错误信息
                    error_type = r["error"].split(":")[0] if ":" in r["error"] else r["error"]
                    error_counts[error_type] += 1

            for error_type, count in sorted(error_counts.items(), key=lambda x: x[1], reverse=True):
                print(f"  {error_type}: {count}次")
            print()

        # HTTP状态码统计
        status_counts = defaultdict(int)
        for r in self.results:
            if r["status_code"]:
                status_counts[r["status_code"]] += 1

        if status_counts:
            print(f"HTTP状态码分布:")
            for status, count in sorted(status_counts.items()):
                print(f"  {status}: {count}次")
            print()

        print(f"{'='*70}\n")

    def run_scalability_test(self, concurrent_levels=None, requests_per_level=50, uuid_scenario="file_virus"):
        """运行可扩展性测试（测试不同并发级别）

        Args:
            concurrent_levels: 并发级别列表，默认 [1, 5, 10, 20, 30, 40, 50]
            requests_per_level: 每个级别的请求数
            uuid_scenario: UUID场景
        """
        if concurrent_levels is None:
            concurrent_levels = [1, 5, 10, 20, 30, 40, 50]

        print(f"\n{'='*70}")
        print(f"可扩展性测试 (多端口模式)")
        print(f"{'='*70}")
        print(f"N8N端口数: {len(self.ports)} (端口: {self.ports})")
        print(f"测试并发级别: {concurrent_levels}")
        print(f"每级别请求数: {requests_per_level}")
        print(f"测试场景: {uuid_scenario}")
        print(f"{'='*70}\n")

        scalability_results = []

        for concurrent in concurrent_levels:
            print(f"\n测试并发级别: {concurrent}")
            results = self.run_concurrent_test(concurrent, requests_per_level, uuid_scenario)

            # 汇总结果
            successful = sum(1 for r in results if r["success"])
            response_times = [r["response_time"] for r in results if r["success"]]
            total_time = max(r["start_time"] + r["response_time"] for r in results) - min(r["start_time"] for r in results) if results else 0

            summary = {
                "concurrent_users": concurrent,
                "n8n_instances": len(self.ports),
                "total_requests": requests_per_level,
                "successful": successful,
                "success_rate": (successful / requests_per_level * 100) if requests_per_level > 0 else 0,
                "avg_response_time": statistics.mean(response_times) if response_times else 0,
                "median_response_time": statistics.median(response_times) if response_times else 0,
                "p95_response_time": sorted(response_times)[int(len(response_times) * 0.95)] if response_times else 0,
                "throughput": requests_per_level / total_time if total_time > 0 else 0
            }

            scalability_results.append(summary)

        # 显示汇总表格
        print(f"\n{'='*70}")
        print(f"可扩展性测试汇总")
        print(f"{'='*70}\n")
        print(f"N8N实例数: {len(self.ports)}")
        print()
        print(f"{'并发数':<10} {'成功率':<10} {'平均响应(s)':<15} {'P95响应(s)':<15} {'吞吐量(req/s)':<15}")
        print(f"{'-'*70}")

        for summary in scalability_results:
            print(f"{summary['concurrent_users']:<10} "
                  f"{summary['success_rate']:<9.1f}% "
                  f"{summary['avg_response_time']:<15.3f} "
                  f"{summary['p95_response_time']:<15.3f} "
                  f"{summary['throughput']:<15.2f}")

        print(f"\n{'='*70}\n")

        return scalability_results

    def save_results(self, filename=None, test_config=None):
        """保存测试结果到JSON文件"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"test_results_multiport_{timestamp}.json"

        # 准备完整的测试报告
        report = {
            "测试环境": get_system_info(),
            "测试配置": test_config or {},
            "N8N配置": {
                "端口列表": self.ports,
                "实例数量": len(self.ports)
            },
            "端口统计": self.port_stats,
            "详细结果": self.results
        }

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"测试结果已保存到: {filename}")
        return filename

    def generate_chart(self, scalability_results, filename=None):
        """生成性能图表（需要matplotlib）"""
        try:
            import matplotlib.pyplot as plt
            import matplotlib
            matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
            matplotlib.rcParams['axes.unicode_minus'] = False
        except ImportError:
            print("[WARNING] 未安装matplotlib，跳过图表生成")
            print("   安装命令: pip install matplotlib")
            return None

        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"performance_chart_multiport_{timestamp}.png"

        concurrent_levels = [r["concurrent_users"] for r in scalability_results]
        avg_times = [r["avg_response_time"] for r in scalability_results]
        p95_times = [r["p95_response_time"] for r in scalability_results]
        success_rates = [r["success_rate"] for r in scalability_results]
        throughputs = [r["throughput"] for r in scalability_results]

        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle(f'N8N工作流多端口并发性能测试 ({len(self.ports)}个实例)', fontsize=16, fontweight='bold')

        # 图1: 平均响应时间
        axes[0, 0].plot(concurrent_levels, avg_times, marker='o', linewidth=2, color='#2E86AB')
        axes[0, 0].set_xlabel('并发用户数')
        axes[0, 0].set_ylabel('平均响应时间 (秒)')
        axes[0, 0].set_title('平均响应时间 vs 并发数')
        axes[0, 0].grid(True, alpha=0.3)

        # 图2: 吞吐量
        axes[0, 1].plot(concurrent_levels, throughputs, marker='s', linewidth=2, color='#F18F01')
        axes[0, 1].set_xlabel('并发用户数')
        axes[0, 1].set_ylabel('吞吐量 (请求/秒)')
        axes[0, 1].set_title('吞吐量 vs 并发数')
        axes[0, 1].grid(True, alpha=0.3)

        # 图3: 成功率
        axes[1, 0].plot(concurrent_levels, success_rates, marker='^', linewidth=2, color='#2A9D8F')
        axes[1, 0].set_xlabel('并发用户数')
        axes[1, 0].set_ylabel('成功率 (%)')
        axes[1, 0].set_title('成功率 vs 并发数')
        axes[1, 0].set_ylim([0, 105])
        axes[1, 0].grid(True, alpha=0.3)

        # 图4: 响应时间对比
        axes[1, 1].plot(concurrent_levels, avg_times, marker='o', linewidth=2, label='平均响应时间', color='#2E86AB')
        axes[1, 1].plot(concurrent_levels, p95_times, marker='s', linewidth=2, label='P95响应时间', color='#A23B72')
        axes[1, 1].set_xlabel('并发用户数')
        axes[1, 1].set_ylabel('响应时间 (秒)')
        axes[1, 1].set_title('响应时间综合对比')
        axes[1, 1].legend()
        axes[1, 1].grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"性能图表已保存到: {filename}")

        return filename


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="N8N工作流多端口并发性能测试工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 使用3个n8n实例测试
  python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --concurrent 10 --requests 100

  # 可扩展性测试（多个并发级别）
  python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --scalability --chart

  # 测试不同场景
  python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --scenario process_chain

  # 保存结果到文件
  python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --scalability --save results.json
        """
    )

    parser.add_argument(
        '--ports', '-p',
        type=int,
        nargs='+',
        default=[5678],
        help='N8N端口列表，如: --ports 5678 5679 5680 (默认: 5678)'
    )

    parser.add_argument(
        '--concurrent', '-c',
        type=int,
        default=10,
        help='并发用户数 (默认: 10)'
    )

    parser.add_argument(
        '--requests', '-r',
        type=int,
        default=50,
        help='总请求数 (默认: 50)'
    )

    parser.add_argument(
        '--scenario', '-s',
        choices=['file_virus', 'process_chain', 'mixed'],
        default='file_virus',
        help='测试场景 (默认: file_virus)'
    )

    parser.add_argument(
        '--scalability',
        action='store_true',
        help='运行可扩展性测试（测试多个并发级别）'
    )

    parser.add_argument(
        '--levels', '-l',
        type=int,
        nargs='+',
        default=[1, 5, 10, 20, 30, 40, 50],
        help='可扩展性测试的并发级别 (默认: 1 5 10 20 30 40 50)'
    )

    parser.add_argument(
        '--chart',
        action='store_true',
        help='生成性能图表（需要安装matplotlib）'
    )

    parser.add_argument(
        '--save',
        type=str,
        help='保存结果到指定JSON文件'
    )

    parser.add_argument(
        '--api-url',
        type=str,
        default=MOCK_API_URL,
        help=f'Mock API URL (默认: {MOCK_API_URL})'
    )

    args = parser.parse_args()

    # 创建测试器
    print(f"\n初始化多端口测试器...")
    print(f"配置端口: {args.ports}")
    print(f"端口数量: {len(args.ports)}")
    print()

    tester = MultiPortWorkflowTester(
        ports=args.ports,
        mock_api_url=args.api_url
    )

    # 检查服务器健康状态
    if not tester.check_servers_health():
        print("\n[WARNING] 服务器健康检查失败，是否继续测试？(y/n): ", end='')
        choice = input().strip().lower()
        if choice != 'y':
            print("测试已取消")
            sys.exit(1)

    # 运行测试
    scalability_results = None

    if args.scalability:
        # 可扩展性测试
        scalability_results = tester.run_scalability_test(
            concurrent_levels=args.levels,
            requests_per_level=args.requests,
            uuid_scenario=args.scenario
        )
    else:
        # 单一并发级别测试
        tester.run_concurrent_test(
            concurrent_users=args.concurrent,
            total_requests=args.requests,
            uuid_scenario=args.scenario
        )

    # 保存结果
    if args.save:
        test_config = {
            "n8n_ports": args.ports,
            "n8n_instances": len(args.ports),
            "mock_api_url": args.api_url,
            "测试场景": args.scenario,
            "并发用户数": args.concurrent,
            "总请求数": args.requests,
            "是否为可扩展性测试": args.scalability,
            "并发级别": args.levels if args.scalability else None
        }
        tester.save_results(args.save, test_config)

    # 生成图表
    if args.chart and scalability_results:
        tester.generate_chart(scalability_results)
    elif args.chart and not scalability_results:
        print("[WARNING] 需要运行可扩展性测试 (--scalability) 才能生成图表")

    print("\n测试完成!")


if __name__ == "__main__":
    main()
