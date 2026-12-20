export function SimulatedBadge() {
  return (
    <span
      title="This value is simulated for demonstration, not measured from the video."
      className="ml-auto text-[10px] font-bold px-2 py-1 rounded-md border border-amber-500/30 bg-amber-500/10 text-amber-400 uppercase tracking-widest"
    >
      Simulated
    </span>
  )
}

export function LiveBadge() {
  return (
    <span
      title="Computed from the detected face landmarks."
      className="ml-auto text-[10px] font-bold px-2 py-1 rounded-md border border-brand-emerald/30 bg-brand-emerald/10 text-brand-emerald uppercase tracking-widest"
    >
      Computed
    </span>
  )
}
