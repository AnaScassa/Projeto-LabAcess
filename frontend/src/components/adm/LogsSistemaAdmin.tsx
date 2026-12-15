import { useCallback, useEffect, useState } from "react";
import { listarLogsSistema, type LogSistema } from "../../services/logSistema";
import AdminLogCard from "./AdminLogCard";
import AdminLogPagination, { ADMIN_LOG_ROWS_PER_PAGE } from "./AdminLogPagination";

function aparenciaAcao(acao: string) {
  const acaoNormalizada = acao.toLocaleLowerCase("pt-BR");

  if (acaoNormalizada.includes("upload")) {
    return { icone: "fa-upload", cor: "#5b5bd6", fundo: "#eeeeff" };
  }
  if (acaoNormalizada.includes("buscou")) {
    return { icone: "fa-search", cor: "#087f8c", fundo: "#e5f7f8" };
  }
  if (acaoNormalizada.includes("logout")) {
    return { icone: "fa-sign-out-alt", cor: "#64748b", fundo: "#f1f5f9" };
  }
  if (acaoNormalizada.includes("email")) {
    return { icone: "fa-envelope", cor: "#c27a12", fundo: "#fff5df" };
  }
  if (acaoNormalizada.includes("acesso")) {
    return { icone: "fa-eye", cor: "#1769aa", fundo: "#e9f3ff" };
  }

  return { icone: "fa-bolt", cor: "#475569", fundo: "#f1f5f9" };
}

function formatarData(dataHora: string) {
  const data = new Date(dataHora);
  return Number.isNaN(data.getTime()) ? dataHora : data.toLocaleString("pt-BR", { dateStyle: "medium", timeStyle: "short" });
}

export default function LogsSistemaAdmin() {
  const [logs, setLogs] = useState<LogSistema[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [atualizando, setAtualizando] = useState(false);
  const [mensagemErro, setMensagemErro] = useState<string | null>(null);
  const [pagina, setPagina] = useState(0);

  const carregarLogs = useCallback(async () => {
    setAtualizando(true);
    try {
      setLogs(await listarLogsSistema());
      setMensagemErro(null);
    } catch (error) {
      console.error("Erro ao carregar logs do sistema:", error);
      setMensagemErro("Não foi possível carregar as atividades do sistema.");
    } finally {
      setCarregando(false);
      setAtualizando(false);
    }
  }, []);

  useEffect(() => {
    void carregarLogs();
  }, [carregarLogs]);

  const logsVisiveis = logs.slice(
    pagina * ADMIN_LOG_ROWS_PER_PAGE,
    (pagina + 1) * ADMIN_LOG_ROWS_PER_PAGE,
  );

  return (
    <AdminLogCard title="Histórico de atividades" description="Ações recentes realizadas nesta conta" icon="fa-history" 
      accentColor="#007bff" accentBackground="rgba(0, 123, 255, 0.12)" count={carregando || mensagemErro ? null : logs.length} 
      countLabel="registro(s)" refreshing={atualizando} onRefresh={() => void carregarLogs()} 
      footer="A lista mostra as atividades registradas para o usuário autenticado."
      pagination={<AdminLogPagination currentPage={pagina} totalItems={logs.length} onPageChange={setPagina} />}
    >
        {mensagemErro ? (
          <div className="alert alert-danger m-4" role="alert">{mensagemErro}</div>
        ) : carregando ? (
          <div className="d-flex align-items-center justify-content-center text-secondary p-5" role="status">
            <span className="spinner-border spinner-border-sm mr-2" aria-hidden="true"></span>
            Carregando atividades...
          </div>
        ) : logs.length === 0 ? (
          <div className="text-center text-secondary px-4 py-5">
            <i className="far fa-folder-open mb-3" style={{ fontSize: "30px", color: "#94a3b8" }} aria-hidden="true"></i>
            <p className="font-weight-bold text-dark mb-1">Nenhuma atividade registrada</p>
            <small>As ações realizadas aparecerão aqui.</small>
          </div>
        ) : (
          <div>
            {logsVisiveis.map((log, index) => {
              const aparencia = aparenciaAcao(log.acao);
              return (
                <article key={log.id} className="d-flex align-items-start px-4 py-3" 
                  style={{ borderBottom: index < logsVisiveis.length - 1 ? "1px solid #edf1f5" : undefined }}
                >
                  <span className="d-flex align-items-center justify-content-center flex-shrink-0 mr-3"
                    style={{ width: "38px", height: "38px", borderRadius: "12px", backgroundColor: aparencia.fundo, color: aparencia.cor}}
                  >
                    <i className={`fas ${aparencia.icone}`} aria-hidden="true" style={{ marginRight: "0" }}></i>
                  </span>
                  <div className="flex-grow-1" style={{ minWidth: 0 }}>
                    <div className="d-flex flex-wrap justify-content-between align-items-center">
                      <strong className="text-dark mr-3">{log.acao}</strong>
                      <time className="small text-muted" dateTime={log.data_hora}>
                        {formatarData(log.data_hora)}
                      </time>
                    </div>
                    <div className="d-flex flex-wrap align-items-center mt-2" style={{ gap: "8px" }}>
                      <span className="small px-2 py-1" style={{ color: "#31516f", backgroundColor: "#f3f6fa", borderRadius: "6px" }}>
                        Usuário ID: {log.id_usuario}
                      </span>
                      <span className="small text-muted mr-2">Página</span>
                      <code className="px-2 py-1" style={{ color: "#31516f", backgroundColor: "#f3f6fa", borderRadius: "6px", overflowWrap: "anywhere"}}>
                        {log.pagina}
                      </code>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}
    </AdminLogCard>
  );
}
