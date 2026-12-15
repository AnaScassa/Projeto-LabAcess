import { useEffect } from "react";

export const ADMIN_LOG_ROWS_PER_PAGE = 20;

type AdminLogPaginationProps = {
  currentPage: number;
  totalItems: number;
  onPageChange: (page: number) => void;
};

function getVisiblePages(current: number, total: number): (number | string)[] {
  if (total <= 6) return Array.from({ length: total }, (_, index) => index);

  const pages: (number | string)[] = [0];
  if (current > 3) pages.push("...");

  const start = Math.max(1, current - 1);
  const end = Math.min(total - 2, current + 1);
  for (let index = start; index <= end; index++) {
    pages.push(index);
  }

  if (current < total - 4) pages.push("...");
  pages.push(total - 1);
  return pages;
}

export default function AdminLogPagination({
  currentPage,
  totalItems,
  onPageChange,
}: AdminLogPaginationProps) {
  const totalPages = Math.ceil(totalItems / ADMIN_LOG_ROWS_PER_PAGE);
  const visiblePages = getVisiblePages(currentPage, totalPages);

  useEffect(() => {
    if (totalPages > 0 && currentPage >= totalPages) {
      onPageChange(totalPages - 1);
    }
  }, [currentPage, onPageChange, totalPages]);

  if (totalPages <= 1) return null;

  return (
    <nav className="d-flex justify-content-end flex-shrink-0 ml-auto" aria-label="Paginação dos registros">
      <div className="dataTables_paginate paging_simple_numbers" style={{ maxWidth: "100%", overflowX: "auto" }}>
        <ul className="pagination mb-0 flex-wrap">
          <li className={`paginate_button page-item ${currentPage === 0 ? "disabled" : ""}`}>
            <button type="button" className="page-link" onClick={() => onPageChange(Math.max(0, currentPage - 1))} disabled={currentPage === 0}>
              Anterior
            </button>
          </li>

          {visiblePages.map((item, index) => {
            if (typeof item === "string") {
              return (
                <li key={`ellipsis-${index}`} className="paginate_button page-item disabled">
                  <span className="page-link">...</span>
                </li>
              );
            }

            return (
              <li key={item} className={`paginate_button page-item ${currentPage === item ? "active" : ""}`}>
                <button type="button" className="page-link" onClick={() => onPageChange(item)} aria-current={currentPage === item ? "page" : undefined}>
                  {item + 1}
                </button>
              </li>
            );
          })}

          <li className={`paginate_button page-item ${currentPage >= totalPages - 1 ? "disabled" : ""}`}>
            <button type="button" className="page-link" onClick={() => onPageChange(Math.min(totalPages - 1, currentPage + 1))} disabled={currentPage >= totalPages - 1}>
              Próximo
            </button>
          </li>
        </ul>
      </div>
    </nav>
  );
}
