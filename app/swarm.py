import asyncio
import logging
from typing import Dict, Any, Callable

logger = logging.getLogger(__name__)

class SwarmWorker:
    """
    An independent worker node in the Vibe-Trading Swarm architecture.
    """
    def __init__(self, name: str, task_func: Callable):
        self.name = name
        self.task_func = task_func
        self.inbox = asyncio.Queue()
        self.outbox = asyncio.Queue()
        self.is_running = False

    async def run(self):
        self.is_running = True
        logger.info(f"SwarmWorker [{self.name}] started.")
        while self.is_running:
            try:
                # Wait for a message
                message = await self.inbox.get()
                
                # Execute worker specific task
                result = await self.task_func(message)
                
                # Send result to outbox
                if result is not None:
                    await self.outbox.put(result)
                    
                self.inbox.task_done()
            except Exception as e:
                logger.error(f"Worker [{self.name}] encountered error: {e}")
                await asyncio.sleep(1)

class SwarmManager:
    """
    Orchestrates multiple SwarmWorkers, routing messages between them.
    This acts as the 'GOD agent' or router from the Munder Difflin spec.
    """
    def __init__(self):
        self.workers: Dict[str, SwarmWorker] = {}
        
    def register_worker(self, worker: SwarmWorker):
        self.workers[worker.name] = worker
        
    async def dispatch(self, target_worker: str, payload: Any):
        if target_worker in self.workers:
            await self.workers[target_worker].inbox.put(payload)
            
    async def start_all(self):
        tasks = []
        for worker in self.workers.values():
            tasks.append(asyncio.create_task(worker.run()))
        return tasks
