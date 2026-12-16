import { useEffect, useState } from "react";
import {
  getUsuariosAtivosPorPorta,
  type PortaComUsuariosAtivos,
} from "../../services/usuariosAtivos";
import type { Usuario } from "../../types/Usuario";
import TableBody from "../style/TableBody";

const CORES_PORTA = ["#007bff", "#28a745", "#dc3545", "#fd7e14", "#6f42c1", "#17a2b8"];

export type UsuarioAtivo = {
  usuario_id: string;
  desc_area: string;
  ent_sai: string;
  data_acesso: string;
};

export type UsuarioComNome = UsuarioAtivo & {
  nome_usuario: string;
};

export function prepararUsuariosAtivos(usuarios: Usuario[], ativos: UsuarioAtivo[]) {
  const usuariosComNome: UsuarioComNome[] = ativos.map((ativo) => {
    const usuario = usuarios.find(
      (u) => String(u.matricula) === String(ativo.usuario_id)
    );

    return {
      ...ativo,
      nome_usuario: usuario?.nome_usuario ?? "Não encontrado",
    };
  });

  const ordenarPorData = (lista: UsuarioComNome[]) =>
    [...lista].sort((a, b) => new Date(b.data_acesso).getTime() - new Date(a.data_acesso).getTime());

  return {
    usuariosCCS: ordenarPorData(usuariosComNome.filter((u) =>
      (u.ent_sai === "1" && u.desc_area?.toUpperCase() === "CCS") ||
      (u.ent_sai === "0" && u.desc_area?.toUpperCase() === "CCS_LAB")
    )),
    usuariosLab: ordenarPorData(usuariosComNome.filter((u) =>
      u.ent_sai === "1"
      && (u.desc_area?.toUpperCase() === "LAB" || u.desc_area?.toUpperCase() === "CCS_LAB")
    )),
  };
}

function PortaAtivaCard({porta, nivel, carregando}: {
  porta: PortaComUsuariosAtivos;
  nivel: number;
  carregando: boolean;
}) {
  const cor = CORES_PORTA[nivel % CORES_PORTA.length];

  return (
    <div className="card h-100 shadow-sm border-0 rounded-3 overflow-hidden position-relative">
        <div aria-hidden="true" className="position-absolute start-0 end-0 top-0" 
          style={{ height: "6px", backgroundColor: cor, zIndex: 2 }}>  
        </div>
        <div className="card-header bg-white border-bottom px-4 py-3">
          <div className="d-flex align-items-center gap-2">
            <i className="fas fa-door-open" style={{ color: cor }} aria-hidden="true"></i>
            <h5 className="mb-0 fw-semibold text-dark">Usuários ativos na porta {porta.porta}</h5>
          </div>
        </div>

        <div className="card-body p-0 overflow-auto" style={{ height: "350px" }}>
          <table className="table table-hover mb-0">
            <thead className="table-light sticky-top" style={{ zIndex: 1 }}>
              <tr>
                <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold">Usuário</th>
                <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold text-end">Última entrada</th>
              </tr>
            </thead>
            <TableBody data={porta.usuarios} colSpan={2} loading={carregando} 
              emptyMessage={`Nenhum usuário ativo na porta ${porta.porta}.`} renderRow={(usuario) => (
                <tr key={usuario.usuario_id}>
                  <td className="px-4 py-3 align-middle">
                    <span className="fw-semibold text-dark">{usuario.nome_usuario}</span>
                  </td>
                  <td className="px-4 py-3 align-middle text-end text-secondary text-nowrap">
                    {new Date(usuario.data_acesso).toLocaleTimeString("pt-BR", {
                      hour: "2-digit",
                      minute: "2-digit",
                      second: "2-digit",
                    })}
                  </td>
                </tr>
              )}
            />
          </table>
        </div>

        <div className="card-footer bg-light border-0 px-4 py-3">
          <span className="text-secondary small">
            <i className="fas fa-users me-2" aria-hidden="true"></i>
            {porta.usuarios.length} usuários ativos
          </span>
        </div>
    </div>
  );
}

export default function StatusAluno() {
  const [portas, setPortas] = useState<PortaComUsuariosAtivos[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);

  const portasPlanas: PortaComUsuariosAtivos[] = [];

  function adicionarPortas(portasParaAdicionar: PortaComUsuariosAtivos[]) {
    portasParaAdicionar.forEach((porta) => {
      portasPlanas.push(porta);
      adicionarPortas(porta.filhos);
    });
  }

  adicionarPortas(portas);

  useEffect(() => {
    async function carregar() {
      try {
        setPortas(await getUsuariosAtivosPorPorta());
      } catch (error) {
        console.error(error);
        setErro("Não foi possível carregar os usuários ativos.");
      } finally {
        setCarregando(false);
      }
    }

    carregar();
  }, []);

  return (
    <div className="row g-4">
      {erro && (
        <div className="col-12 mb-4">
          <div className="alert alert-danger" role="alert">{erro}</div>
        </div>
      )}
      {carregando && portas.length === 0 && (
        <div className="col-12 text-muted" role="status">Carregando portas ativas...</div>
      )}
      {!carregando && !erro && portas.length === 0 && (
        <div className="col-12 text-muted">Nenhuma porta ativa configurada.</div>
      )}
      {portasPlanas.map((porta, indice) => {
        const ultimoCardImpar = portasPlanas.length % 2 !== 0 && indice === portasPlanas.length - 1;

        return (
          <div key={porta.porta} className={ultimoCardImpar ? "col-12 mb-4" : "col-12 col-md-6 mb-4"}>
            <PortaAtivaCard porta={porta} nivel={indice} carregando={carregando}/>
          </div>
        );
      })}
    </div>
  );
}