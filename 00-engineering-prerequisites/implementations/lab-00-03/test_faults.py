"""Đặc tả nghiệm thu LAB-00-03: client chạy với mock server thật lỗi 30%."""

import asyncio
import importlib.util
import random
import threading
from pathlib import Path

from wb_client import ClientError, ResilientClient
from wb_config import Settings

spec = importlib.util.spec_from_file_location(
    "fault_server", Path(__file__).with_name("fault_server.py")
)
fault_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fault_server)


def test_success_rate_under_30_percent_faults():
    server = fault_server.make_server(port=0, rate=0.3, hang_s=0.3, seed=1)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    async def scenario():
        settings = Settings(
            base_url=f"http://127.0.0.1:{server.server_address[1]}",
            read_timeout=0.15,
            max_attempts=6,
        )

        async def no_wait(_):
            await asyncio.sleep(0)

        limit = asyncio.Semaphore(10)
        async with ResilientClient(settings, sleep=no_wait, rng=random.Random(0)) as client:

            async def one():
                async with limit:
                    try:
                        await client.request("GET", "/data")
                        return 1
                    except ClientError:
                        return 0

            return sum(await asyncio.gather(*(one() for _ in range(200))))

    try:
        assert asyncio.run(scenario()) / 200 >= 0.99
    finally:
        server.shutdown()
        server.server_close()
