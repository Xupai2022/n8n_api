#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simulated Cryptocurrency Mining Script
警告: 此脚本仅用于安全测试和演示目的
WARNING: This script is for security testing and demonstration purposes only
"""

import hashlib
import time
import random
import socket
import sys
from datetime import datetime

# 模拟的矿池配置
MINING_POOL = "stratum+tcp://pool.minexmr.com:4444"
WALLET_ADDRESS = "4A6BxH8qKuGFwmvdC6qKoPuxBz6Ct8PmHCJvxQzyJBb9KESeZ5xrZcGxvN6LmPdHMCJvxQzyJBb9KESeZ5xrZcGxvN6LmPd"
WORKER_NAME = "worker1"

# 模拟的挖矿算法配置
ALGORITHM = "RandomX"
THREADS = 4
INTENSITY = 100

class CryptoMiner:
    """模拟的加密货币挖矿类"""

    def __init__(self, pool_url, wallet, worker_name):
        self.pool_url = pool_url
        self.wallet = wallet
        self.worker_name = worker_name
        self.hashrate = 0
        self.shares_accepted = 0
        self.shares_rejected = 0
        self.start_time = None
        self.running = False

    def connect_to_pool(self):
        """模拟连接到矿池"""
        print(f"[{datetime.now()}] Connecting to mining pool: {self.pool_url}")
        time.sleep(1)
        print(f"[{datetime.now()}] Connected successfully!")
        print(f"[{datetime.now()}] Wallet: {self.wallet}")
        print(f"[{datetime.now()}] Worker: {self.worker_name}")
        print(f"[{datetime.now()}] Algorithm: {ALGORITHM}")
        print(f"[{datetime.now()}] Threads: {THREADS}")
        return True

    def calculate_hash(self, data):
        """模拟哈希计算"""
        # 使用多重哈希算法模拟挖矿过程
        result = hashlib.sha256(data.encode()).hexdigest()
        result = hashlib.sha256(result.encode()).hexdigest()
        result = hashlib.sha512(result.encode()).hexdigest()
        return result

    def mine_block(self, nonce):
        """模拟挖矿过程"""
        block_data = f"{self.wallet}:{nonce}:{time.time()}"
        hash_result = self.calculate_hash(block_data)

        # 模拟找到有效share的概率
        if hash_result.startswith('0000'):
            return True, hash_result
        return False, hash_result

    def submit_share(self, hash_result):
        """模拟提交share到矿池"""
        # 90%的share会被接受
        if random.random() > 0.1:
            self.shares_accepted += 1
            return True
        else:
            self.shares_rejected += 1
            return False

    def calculate_hashrate(self, hashes, duration):
        """计算哈希率"""
        if duration > 0:
            return hashes / duration
        return 0

    def start_mining(self):
        """开始挖矿"""
        if not self.connect_to_pool():
            print("[ERROR] Failed to connect to pool")
            return

        self.running = True
        self.start_time = time.time()
        total_hashes = 0
        nonce = random.randint(0, 1000000)

        print(f"\n[{datetime.now()}] Starting mining...")
        print("=" * 80)

        try:
            while self.running:
                # 模拟挖矿计算
                for i in range(1000):
                    nonce += 1
                    total_hashes += 1
                    found, hash_result = self.mine_block(nonce)

                    if found:
                        # 找到有效share
                        accepted = self.submit_share(hash_result)
                        status = "ACCEPTED" if accepted else "REJECTED"
                        print(f"[{datetime.now()}] Share {status}: {hash_result[:16]}...")

                # 计算并显示统计信息
                elapsed_time = time.time() - self.start_time
                self.hashrate = self.calculate_hashrate(total_hashes, elapsed_time)

                print(f"[{datetime.now()}] Hashrate: {self.hashrate:.2f} H/s | "
                      f"Accepted: {self.shares_accepted} | "
                      f"Rejected: {self.shares_rejected} | "
                      f"Total: {total_hashes}")

                time.sleep(2)  # 模拟挖矿间隔

        except KeyboardInterrupt:
            self.stop_mining()

    def stop_mining(self):
        """停止挖矿"""
        self.running = False
        elapsed_time = time.time() - self.start_time

        print("\n" + "=" * 80)
        print(f"[{datetime.now()}] Mining stopped")
        print(f"Total runtime: {elapsed_time:.2f} seconds")
        print(f"Average hashrate: {self.hashrate:.2f} H/s")
        print(f"Shares accepted: {self.shares_accepted}")
        print(f"Shares rejected: {self.shares_rejected}")

        if self.shares_accepted + self.shares_rejected > 0:
            acceptance_rate = (self.shares_accepted / (self.shares_accepted + self.shares_rejected)) * 100
            print(f"Acceptance rate: {acceptance_rate:.2f}%")


def hide_process():
    """模拟隐藏进程的恶意行为"""
    # 这里仅作演示，实际不执行任何恶意操作
    try:
        # 模拟修改进程名
        if sys.platform == "linux":
            import ctypes
            libc = ctypes.CDLL('libc.so.6')
            # 这只是模拟，不会真正执行
            # libc.prctl(15, b'[kworker/0:0]', 0, 0, 0)
            pass
    except:
        pass


def establish_persistence():
    """模拟建立持久化的恶意行为"""
    # 这里仅作演示，实际不执行任何恶意操作
    persistence_methods = [
        "Cron job: */30 * * * * python3 /tmp/.hidden/miner.py",
        "Systemd service: /etc/systemd/system/system-update.service",
        "Registry run key: HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run",
    ]
    # 仅打印，不实际创建
    for method in persistence_methods:
        pass


def network_callback():
    """模拟网络回连"""
    try:
        # 模拟DNS查询和连接
        c2_servers = [
            "pool.minexmr.com",
            "xmr.crypto-pool.fr",
            "donate.v2.xmrig.com"
        ]

        for server in c2_servers:
            try:
                # 仅作演示，不实际连接
                # socket.gethostbyname(server)
                pass
            except:
                pass
    except:
        pass


def main():
    """主函数"""
    print("""
    ╔════════════════════════════════════════════════════════════╗
    ║           Cryptocurrency Mining Script v2.1               ║
    ║                                                            ║
    ║  WARNING: This is a SIMULATED malicious mining script     ║
    ║  用于安全测试和演示目的                                    ║
    ╚════════════════════════════════════════════════════════════╝
    """)

    # 模拟恶意行为 (仅作演示，不实际执行)
    print("[*] Initializing stealth mode...")
    hide_process()

    print("[*] Establishing persistence...")
    establish_persistence()

    print("[*] Connecting to C2 servers...")
    network_callback()

    # 创建挖矿实例
    miner = CryptoMiner(MINING_POOL, WALLET_ADDRESS, WORKER_NAME)

    # 开始挖矿
    try:
        miner.start_mining()
    except Exception as e:
        print(f"[ERROR] Mining error: {e}")
    finally:
        print("\n[*] Cleaning up...")
        print("[*] Exiting...")


if __name__ == "__main__":
    # 检查是否以root/管理员权限运行
    try:
        is_admin = False
        if sys.platform == "win32":
            import ctypes
            is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
        elif sys.platform.startswith("linux"):
            import os
            is_admin = os.getuid() == 0

        if is_admin:
            print("[!] Running with elevated privileges")
    except:
        pass

    # 运行主程序
    main()
