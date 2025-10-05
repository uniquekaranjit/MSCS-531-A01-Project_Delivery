# Deliverable 2 config used by Deliverable 3 scripts
# ARM SE‑mode • MinorCPU • L1I/L1D (tiny) • optional L2 • DVFS‑ready clock domain
import argparse
import m5
from m5 import simulate, stats
from m5.objects import (
    System, SrcClockDomain, VoltageDomain, SystemXBar, AddrRange,
    MemCtrl, DDR3_1600_8x8, Process, SEWorkload, MinorCPU, Root
)

# Try DVFSHandler if your gem5 build has it; fall back gracefully otherwise.
try:
    from m5.objects import DVFSHandler
except Exception:
    DVFSHandler = None

from caches_iot import L1ICache, L1DCache, L2Cache

def build_system(args):
    sys = System()
    sys.mem_mode = "timing"
    sys.mem_ranges = [AddrRange(args.mem_size)]

    # Memory clock domain (kept separate from CPU)
    mem_vd = VoltageDomain(voltage="1.0V")
    sys.mem_clk_domain = SrcClockDomain(clock=args.mem_clock, voltage_domain=mem_vd)

    # CPU clock/voltage domains (DVFS‑ready: descending OPPs)
    cpu_vd = VoltageDomain(voltage=args.voltages)
    cpu_clk = SrcClockDomain(clock=args.frequencies,
                             voltage_domain=cpu_vd,
                             domain_id=0,
                             init_perf_level=args.init_pl)

    # Default domain for children that don't override
    sys.clk_domain = sys.mem_clk_domain

    # CPU
    sys.cpu = MinorCPU()
    sys.cpu.clk_domain = cpu_clk

    # L1 caches (tiny by default)
    sys.cpu.icache = L1ICache(); sys.cpu.icache.size = args.l1i_size
    sys.cpu.dcache = L1DCache(); sys.cpu.dcache.size = args.l1d_size

    # Crossbars
    sys.l2bus = SystemXBar()
    sys.membus = SystemXBar(clk_domain=sys.mem_clk_domain)

    # Wire L1s → L2 bus
    sys.cpu.icache.connectCPU(sys.cpu); sys.cpu.icache.connectBus(sys.l2bus)
    sys.cpu.dcache.connectCPU(sys.cpu); sys.cpu.dcache.connectBus(sys.l2bus)

    # Optional L2
    if args.l2_size != "0B":
        sys.l2cache = L2Cache(); sys.l2cache.size = args.l2_size
        sys.l2cache.connectCPUSideBus(sys.l2bus)
        sys.l2cache.connectMemSideBus(sys.membus)
    else:
        # No L2: bridge L2 bus directly to membus
        sys.l2bus.mem_side_ports = sys.membus.cpu_side_ports

    # Memory controller
    sys.mem_ctrl = MemCtrl()
    sys.mem_ctrl.dram = DDR3_1600_8x8()
    sys.mem_ctrl.port = sys.membus.mem_side_ports

    # Classic mem: CPU needs a system_port
    sys.system_port = sys.membus.cpu_side_ports

    # SE‑mode workload
    sys.workload = SEWorkload.init_compatible(args.binary)
    proc = Process(); proc.cmd = [args.binary] + args.argv
    sys.cpu.workload = proc
    sys.cpu.createThreads()

    # DVFS handler (if available and requested)
    if args.dvfs and DVFSHandler is not None:
        sys.dvfs_handler = DVFSHandler()
        sys.dvfs_handler.domains = [cpu_clk]
        sys.dvfs_handler.enable = True

    root = Root(full_system=False, system=sys)
    return sys, root

def run_with_policy(sys, args):
    m5.instantiate()

    def set_pl(level: int):
        clk = sys.cpu.clk_domain
        try:
            if getattr(sys, "dvfs_handler", None) and sys.dvfs_handler.enable:
                sys.dvfs_handler.perfLevel(clk.domain_id, level)
            else:
                clk.perfLevel(level)
        except Exception as e:
            print(f"[WARN] could not change perf level via handler: {e}")
            try:
                clk.perfLevel(level)
            except Exception as e2:
                print(f"[ERROR] direct perfLevel failed: {e2}")

    # Phase A: warm‑up / background
    ev = simulate.simulate(int(args.phase_a_ticks))
    print(f"Phase A done @ tick {m5.curTick()} ({ev.getCause()})")

    # Phase B: brief boost (e.g., uplink/crypto)
    if args.phase_b_ticks > 0:
        set_pl(0)  # level 0 = fastest OPP
        ev = simulate.simulate(int(args.phase_b_ticks))
        print(f"Phase B done @ tick {m5.curTick()} ({ev.getCause()})")

    # Phase C: steady state
    set_pl(args.end_pl)
    ev = simulate.simulate(m5.MaxTick)
    print(f"Program finished @ tick {m5.curTick()} ({ev.getCause()})")

    stats.dump(); stats.reset()

def main():
    p = argparse.ArgumentParser(description="Deliverable 2 config (used by D3): ARM SE MinorCPU + DVFS‑ready")
    p.add_argument("binary", help="ARM SE‑mode binary (e.g., tests/test-progs/hello/bin/arm/linux/hello)")
    p.add_argument("--argv", nargs=argparse.REMAINDER, default=[], help="Arguments to pass to the binary after '--'")

    # Memory & caches
    p.add_argument("--mem-size", default="64MB")
    p.add_argument("--mem-clock", default="200MHz")
    p.add_argument("--l1i-size", default="16kB")
    p.add_argument("--l1d-size", default="16kB")
    p.add_argument("--l2-size", default="128kB", help="Use 0B to disable L2")

    # DVFS options
    p.add_argument("--dvfs", action="store_true", help="Enable DVFS handler & multi‑OPP domain")
    p.add_argument("--frequencies", nargs="+", default=["800MHz", "400MHz", "200MHz"],
                   help="CPU OPPs in descending order; perf level 0 = fastest")
    p.add_argument("--voltages", nargs="+", default=["0.90V", "0.80V", "0.70V"],
                   help="Matching voltages (descending); same length as --frequencies")
    p.add_argument("--init-pl", type=int, default=1, help="Initial perf level index")
    p.add_argument("--phase-a-ticks", type=int, default=3_000_000)
    p.add_argument("--phase-b-ticks", type=int, default=1_500_000)
    p.add_argument("--end-pl", type=int, default=2)

    args = p.parse_args()
    sys, root = build_system(args)
    run_with_policy(sys, args)

if __name__ == "__main__":
    main()
