import type { ReactNode } from "react";

type AdminLogCardProps = {
  title: string;
  description: string;
  icon: string;
  accentColor: string;
  accentBackground: string;
  count: number | null;
  countLabel: string;
  refreshing: boolean;
  onRefresh: () => void;
  footer: string;
  pagination?: ReactNode;
  children: ReactNode;
};

export default function AdminLogCard({title, description, icon, accentColor, accentBackground, count, countLabel, refreshing, onRefresh, footer, pagination, children,
}: AdminLogCardProps) {
  return (
    <section className="card shadow-sm rounded-lg overflow-hidden" style={{ borderTop: `4px solid ${accentColor}` }}>
      <header className="card-header bg-white border-bottom px-4 py-3 d-flex align-items-center">
        <span className="d-flex align-items-center justify-content-center flex-shrink-0 mr-3"
          style={{ width: "42px", height: "42px", borderRadius: "12px", backgroundColor: accentBackground, color: accentColor}}>
          <i className={`fas ${icon}`} aria-hidden="true" style={{marginRight: "0px"}}></i>
        </span>
        <div className="flex-grow-1" style={{ minWidth: 0 }}>
          <h6 className="font-weight-bold text-dark mb-0">{title}</h6>
          <small className="text-muted ">{description}</small>
        </div>
        {count !== null && (
          <span className="badge mr-3 px-2 py-2 d-none d-sm-inline-block" style={{ backgroundColor: accentBackground, color: accentColor }}>
            {count} {countLabel}
          </span>
        )}
        <button type="button" className="btn btn-light btn-sm flex-shrink-0" onClick={onRefresh} disabled={refreshing} 
          aria-label={`Atualizar ${title.toLocaleLowerCase("pt-BR")}`} title="Atualizar" style={{ color: accentColor }}
        >
          <i className={`fas fa-sync-alt mr-0 ${refreshing ? "fa-spin" : ""}`} aria-hidden="true"></i>
        </button>
      </header>
      <div className="card-body p-0" style={{ maxHeight: "430px", minHeight: "240px", overflowY: "auto" }}>
        {children}
      </div>
      <footer className="card-footer bg-white text-muted small d-flex flex-wrap justify-content-between align-items-center" style={{ gap: "12px" }}>
        <span>{footer}</span>
        {pagination}
      </footer>
    </section>
  );
}
