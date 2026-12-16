import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export interface AcessoIndevido {
    id: number;
    usuario_id: string;
    usuario?: string;
    usuario__nome_usuario?: string;
    data_acesso: string;
    desc_evento: string;
    desc_area: string;
}

export const buscarAcessosIndevidos = async (): Promise<AcessoIndevido[]> => {
    const response = await authFetch(`${SMARTCARD_API_BASE}/api/acessos-indevidos/`, {
        method: "GET",
    });

    if (!response.ok) {
        throw new Error(`Erro: ${response.status}`);
    }

    return response.json() as Promise<AcessoIndevido[]>;
};
