"""Route only supplied evidence; no autonomous command execution."""
from advanced import analyze_sources
def supervisor(state):
    data=state["inputs"]
    logs=analyze_sources(data.get("logs",{}))
    labels={e["subsystem"] for e in logs["events"]}
    plan=[]
    if labels & {"pcie","usb","wifi","bluetooth","memory"}: plan.append("connectivity")
    if labels & {"power","thermal"} or data.get("turbostat") or data.get("rapl"): plan.append("power")
    if labels & {"gpu"} or data.get("lifecycle") or data.get("gfxinfo"): plan.append("graphics")
    if labels & {"performance","gpu","memory"} or data.get("perfetto_csv"): plan.append("performance")
    return {"plan":plan,"log_report":logs}
