export default function Loading() {
  return (
    <main
      className="app-frame"
      aria-busy="true"
      aria-label="Loading Network Sentinel"
    >
      <section className="loading-shell">
        <div className="skeleton loading-mark" />
        <div className="skeleton loading-title" />
        <p className="eyebrow" role="status">
          Loading tenant telemetry…
        </p>
        <div className="loading-cards" aria-hidden="true">
          {Array.from({ length: 4 }, (_, index) => (
            <div className="skeleton loading-card" key={index} />
          ))}
        </div>
        <div className="skeleton loading-panel" aria-hidden="true" />
      </section>
    </main>
  );
}
