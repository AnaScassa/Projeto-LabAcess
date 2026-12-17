
import { useEffect, useMemo, useState } from "react";
import TableBody from "../style/TableBody";
import { buscarUsuariosSemAcessoLaboratorio, type UsuarioSemAcessoLaboratorio } from "../../services/usuarioSemAcesso";

interface SemAcessoProps {
  tempoInicio: Date | null;
  tempoFim: Date | null;
  categoriasSelecionadas: string[];
}

export default function SemAcesso({
  tempoInicio,
  tempoFim,
  categoriasSelecionadas
}: SemAcessoProps) {

  const [usuarios, setUsuarios] = useState<UsuarioSemAcessoLaboratorio[]>([]);
  const [page, setPage] = useState(0);
  const [sortAsc, setSortAsc] = useState(true);
  const [loading, setLoading] = useState(false);
  const [erro, setErro] = useState("");

  const rowsPerPage = 15;

  useEffect(() => {
    if (!tempoInicio || !tempoFim || categoriasSelecionadas.length === 0) {
      setUsuarios([]);
      setPage(0);
      return;
    }

    let cancelado = false;

    const carregarUsuarios = async () => {
      setLoading(true);
      setErro("");

      try {
        const horaInicial = `${String(tempoInicio.getHours()).padStart(2, "0")}:${String(tempoInicio.getMinutes()).padStart(2, "0")}`;
        const horaFinal = `${String(tempoFim.getHours()).padStart(2, "0")}:${String(tempoFim.getMinutes()).padStart(2, "0")}`;

        const categorias =
          categoriasSelecionadas.includes("todas")
            ? ["ALUNO", "FUNCIONARIO"]
            : categoriasSelecionadas;

        const resultados = await Promise.all(
          categorias.map((categoria) =>
            buscarUsuariosSemAcessoLaboratorio(horaInicial, horaFinal, categoria)
          )
        );

        if (!cancelado) {
          const lista = resultados.flat();

          const usuariosUnicos = Array.from(
            new Map(lista.map((u) => [u.matricula, u])).values()
          );

          setUsuarios(usuariosUnicos);
          setPage(0);
        }

      } catch (error) {
        console.error("Erro ao buscar usuários sem acesso:", error);

        if (!cancelado) {
          setUsuarios([]);
          setErro("Não foi possível carregar os usuários sem acesso.");
        }
      } finally {
        if (!cancelado) {
          setLoading(false);
        }
      }
    };

    carregarUsuarios();

    return () => {
      cancelado = true;
    };

  }, [tempoInicio, tempoFim, categoriasSelecionadas]);

  const semAcessoOrdenado = useMemo(() => {
    return [...usuarios].sort((a, b) =>
      sortAsc
        ? a.usuario.localeCompare(b.usuario, "pt", { sensitivity: "base" })
        : b.usuario.localeCompare(a.usuario, "pt", { sensitivity: "base" })
    );
  }, [usuarios, sortAsc]);

  const totalPaginas = Math.ceil(semAcessoOrdenado.length / rowsPerPage);

  const paginaVisivel = semAcessoOrdenado.slice(
    page * rowsPerPage,
    page * rowsPerPage + rowsPerPage
  );

  const getVisiblePages = (current: number, total: number) => {
    if (total <= 6) {
      return Array.from({ length: total }, (_, i) => i);
    }

    const pages: (number | string)[] = [0];

    if (current > 3) pages.push("...");

    const start = Math.max(1, current - 1);
    const end = Math.min(total - 2, current + 1);

    for (let i = start; i <= end; i++) {
      pages.push(i);
    }

    if (current < total - 4) pages.push("...");

    pages.push(total - 1);

    return pages;
  };

  const visiblePages = getVisiblePages(page, totalPaginas);

  return (
    <div className="card-body p-0">
      <div className="table-responsive">
        <table className="table table-hover mb-0">
          <thead className="table-light">
            <tr>
              <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold"
                style={{ cursor: "pointer" }} onClick={() => {setSortAsc((prev) => !prev); setPage(0);}}
              >
                Usuário {sortAsc ? "▲" : "▼"}
              </th>
            </tr>
          </thead>

          {loading ? (
            <tbody>
              <tr>
                <td className="text-center py-4 text-secondary">
                  Carregando usuários...
                </td>
              </tr>
            </tbody>
          ) : erro ? (
            <tbody>
              <tr>
                <td className="text-center py-4 text-danger">
                  {erro}
                </td>
              </tr>
            </tbody>
          ) : (
            <TableBody
              data={paginaVisivel}
              hasData={semAcessoOrdenado.length > 0}
              colSpan={1}
              emptyMessage="Todos os usuários acessaram o laboratório."
              renderRow={(u, i) => (
                <tr key={u.matricula || i}>
                  <td className="px-4 py-3 align-middle">
                    {u.usuario}
                  </td>
                </tr>
              )}
            />
          )}
        </table>
      </div>

      <div className="d-flex flex-wrap align-items-center justify-content-between gap-3 px-4 py-3">
        <div className="text-secondary small">
          <span className="fw-semibold text-dark">Total:</span>{" "}
          {loading ? "..." : usuarios.length}
        </div>

        <div className="d-flex justify-content-end" style={{ maxWidth: "100%", overflowX: "auto" }}>
          <div className="dataTables_paginate paging_simple_numbers">
            <ul className="pagination mb-0 flex-wrap">
              <li className={`paginate_button page-item ${page === 0 || loading ? "disabled" : ""}`}>
                <button className="page-link" disabled={page === 0 || loading} 
                  onClick={() => setPage((prev) => Math.max(0, prev - 1))}
                >
                  Anterior
                </button>
              </li>

              {visiblePages.map((item, idx) => {
                if (item === "...") {
                  return (
                    <li key={idx} className="paginate_button page-item disabled">
                      <span className="page-link">...</span>
                    </li>
                  );
                }

                const pageNum = item as number;

                return (
                  <li key={idx} className={`paginate_button page-item ${page === pageNum ? "active" : ""}`}>
                    <button className="page-link" disabled={loading} onClick={() => setPage(pageNum)}>
                      {pageNum + 1}
                    </button>
                  </li>
                );
              })}

              <li className={`paginate_button page-item ${page >= totalPaginas - 1 || loading ? "disabled" : ""}`}>
                <button className="page-link" disabled={page >= totalPaginas - 1 || loading} 
                  onClick={() => setPage((prev) => Math.min(totalPaginas - 1, prev + 1))}
                >
                  Próximo
                </button>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
