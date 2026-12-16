import { useEffect, useState } from "react";
import {buscarUltimosAcessos24h, type UltimoAcesso24h} from "../../services/ultimosAcessos24h";
import TableBody from "../style/TableBody";

export default function UltimosAcessos() {
    const [acessosOrdenados, setAcessosOrdenados] = useState<UltimoAcesso24h[]>([]);
    const [loading, setLoading] = useState(true);
    const [erro, setErro] = useState<string | null>(null);

    useEffect(() => {
        let ativo = true;

        async function carregarAcessos() {
            try {
                const dados = await buscarUltimosAcessos24h();
                if (ativo) {
                    setAcessosOrdenados(dados);
                    setErro(null);
                }
            } catch (error) {
                console.error("Erro ao carregar os últimos acessos:", error);
                if (ativo) {
                    setErro(error instanceof Error ? error.message : "Não foi possível carregar os últimos acessos.");
                }
            } finally {
                if (ativo) setLoading(false);
            }
        }

        void carregarAcessos();

        return () => {
            ativo = false;
        };
    }, []);

    return (
        <div className="card border-0 border-top border-primary rounded-3 shadow-sm overflow-hidden m-0 d-flex flex-column" style={{ minHeight: "477px", maxHeight: "477px" }}>

                <div className="card-header bg-white border-bottom px-4 py-3">
                    <div>
                        <div className="d-flex align-items-center">
                            <i className="fas fa-clock text-primary me-2"></i>

                            <h5 className="mb-0 fw-semibold text-dark">
                                Últimos Acessos
                            </h5>
                        </div>

                        <small className="text-secondary">
                            Acessos realizados nas últimas 24 horas
                        </small>
                    </div>
                </div>

                <div className="card-body p-0 overflow-auto m-0" style={{ minHeight: 0, flex: 1 }}>
                    {erro && (<div className="alert alert-danger m-4" role="alert">{erro}</div>)}

                    <table className="table table-hover mb-0">
                        <thead className="table-light sticky-top" style={{ zIndex: 1 }}>
                            <tr>
                                <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold">
                                    Usuário
                                </th>
                                <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold">
                                    Data
                                </th>
                                <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold text-center">
                                    Tipo
                                </th>
                                <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold">
                                    Porta
                                </th>
                            </tr>
                        </thead>


                        <TableBody data={acessosOrdenados} colSpan={4} loading={loading}
                            emptyMessage="Nenhum acesso nas últimas 24 horas." renderRow={(acesso) => {
                                const entrada = acesso.ent_sai === "1";
                                const data = new Date(acesso.data_acesso);
                                return (

                                    <tr key={acesso.id}>
                                        <td className="px-4 py-3 align-middle">
                                            <span className="fw-semibold text-dark">
                                                {acesso.usuario}
                                            </span>
                                        </td>

                                        <td className="px-4 py-3 align-middle text-nowrap">
                                            <div className="d-flex flex-column">
                                                <span className="text-dark">
                                                    {data.toLocaleDateString("pt-BR")}
                                                </span>
                                                <small className="text-secondary">
                                                    {data.toLocaleTimeString("pt-BR", {hour: "2-digit", minute: "2-digit", second: "2-digit"})}
                                                </small>
                                            </div>
                                        </td>

                                        <td className="px-4 py-3 align-middle text-center">
                                            {entrada ? (
                                                <span className="badge bg-success-subtle text-success-emphasis rounded-pill px-3 py-2">
                                                    <i className="fas fa-sign-in-alt me-1"></i>
                                                    Entrada
                                                </span>
                                            ) : (
                                                <span className="badge bg-secondary-subtle text-secondary-emphasis rounded-pill px-3 py-2">
                                                    <i className="fas fa-sign-out-alt me-1"></i>
                                                    Saída
                                                </span>
                                            )}
                                        </td>

                                        <td className="px-4 py-3 align-middle">
                                            <span className="text-secondary">
                                                {acesso.porta}
                                            </span>
                                        </td>
                                    </tr>
                                );
                            }}
                        />
                    </table>
                </div>

                <div className="card-footer bg-light border-0 px-4 py-3">
                    <span className="text-secondary small">
                        <i className="fas fa-history me-2"></i>
                        {acessosOrdenados.length} acessos nas últimas 24 horas
                    </span>
            </div>
        </div>
    );
}