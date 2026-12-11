export default function DemoBanner() {
  if (import.meta.env.VITE_DEMO !== 'true') return null
  return (
    <div style={{
      position: 'fixed', bottom: 0, left: 0, right: 0, zIndex: 1000,
      background: '#1f2937', color: '#fff', padding: '8px 14px',
      fontSize: 13, textAlign: 'center',
    }}>
      Demo with sample data and a fictional profile. Search works; matching, auto-fill and
      editing are disabled. The first load can take about 30 seconds while the server wakes up.
      Run it locally for the full app (see the README).
    </div>
  )
}