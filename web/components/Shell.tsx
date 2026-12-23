"use client";
import { downloadReport } from "@/lib/api";
import { useApp } from "@/lib/state";
import { Sidebar } from "./Sidebar";

const ExportIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" y1="15" x2="12" y2="3" />
  </svg>
);

function Body({ children }: { children: React.ReactNode }) {
  const app = useApp();
  const { meta, filters, count } = app;
  if (app.error) return <div className="alert error">{app.error}</div>;
  if (!meta || !filters || count === null) return <div className="skel" style={{ height: 420 }} />;
  if (count === 0) {
    return (
      <div className="empty-state">
        <div className="et">No customers match the current filters</div>
        <div className="ed">The Contract, Internet service, or Tenure combination is too narrow. Broaden one of them, or reset to the full base.</div>
        <button className="btn" style={{ width: "auto" }} onClick={app.resetFilters}>Reset filters</button>
      </div>
    );
  }
  if (app.customerMissing) return null;      // same as Streamlit: the page stops until the ID is valid
  const n = count.toLocaleString("en-US"), total = meta.total.toLocaleString("en-US");
  return (
    <>
      <div className="ws-header">
        <div className="ws-title">
          <h1>Customer Churn Intelligence</h1>
          <div className="ws-sub">Predict who may leave, understand why, and act before revenue slips.</div>
        </div>
        <div className="ws-right">
          <div className="ws-meta">{meta.model_name} · threshold {meta.threshold.toFixed(2)} · {n} / {total} selected</div>
          <a className="ws-export" role="button" tabIndex={0} onClick={() => downloadReport(filters)}
            onKeyDown={(e) => e.key === "Enter" && downloadReport(filters)}><ExportIcon /><span>Export Report</span></a>
        </div>
      </div>
      {count < 10 && (
        <div className="alert">Only {n} customers match the current filter — some charts may look sparse. Widen Contract, Internet service, or Tenure to broaden the view.</div>
      )}
      {children}
      <div className="foot">Model: <b>{meta.model_name}</b> · threshold <b>{meta.threshold.toFixed(2)}</b> · Business assumptions (offer cost, success rate) are estimates, not dataset facts · Associations, not causes</div>
    </>
  );
}

export function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="app">
      <Sidebar />
      <main className="main"><div className="block-container"><Body>{children}</Body></div></main>
    </div>
  );
}
