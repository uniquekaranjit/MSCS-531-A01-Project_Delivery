# Tiny classic caches for a low‑power IoT core (gem5 classic memory system)
from m5.objects import Cache

class L1Cache(Cache):
    assoc = 2
    tag_latency = 2
    data_latency = 2
    response_latency = 2
    mshrs = 4
    tgts_per_mshr = 8
    size = "16kB"  # can be overridden via CLI

    def connectCPU(self, cpu):
        raise NotImplementedError

    def connectBus(self, bus):
        # Connect L1 to the next-level bus (usually the L2 crossbar)
        self.mem_side = bus.cpu_side_ports

class L1ICache(L1Cache):
    def connectCPU(self, cpu):
        self.cpu_side = cpu.icache_port

class L1DCache(L1Cache):
    def connectCPU(self, cpu):
        self.cpu_side = cpu.dcache_port

class L2Cache(Cache):
    assoc = 8
    tag_latency = 10
    data_latency = 10
    response_latency = 10
    mshrs = 16
    tgts_per_mshr = 12
    size = "128kB"  # can be overridden via CLI

    def connectCPUSideBus(self, bus):
        # L2 sits between the L1 crossbar and the memory bus
        self.cpu_side = bus.mem_side_ports

    def connectMemSideBus(self, bus):
        self.mem_side = bus.cpu_side_ports
