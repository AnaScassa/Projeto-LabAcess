import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export type UltimoAcesso24h = {
    id: number;
    usuario: string;
    usuario_id: string;
    data_acesso: string;
    tipo: "Entrada" | "Saída";
    ent_sai: string;
    porta: string;
    desc_evento: string;
};

export const buscarUltimosAcessos24h = async (): Promise<UltimoAcesso24h[]> => {
    const response = await authFetch(`${SMARTCARD_API_BASE}/api/ultimos-acessos-24h/`, {
        method: "GET",
        headers: {
            "Content-Type": "application/json",
        }
    });

    if (!response.ok) {
        throw new Error(`Erro: ${response.status}`);
    }

    return response.json() as Promise<UltimoAcesso24h[]>;
};