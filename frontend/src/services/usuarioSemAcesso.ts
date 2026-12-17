
import { authFetch } from "./auth";
import { SMARTCARD_API_BASE } from "../utils/static";

export interface UsuarioSemAcessoLaboratorio {
    usuario: string;
    matricula: string;
}

export const buscarUsuariosSemAcessoLaboratorio = async (
    horaInicial: string,
    horaFinal: string,
    categoriaUsuario: string
): Promise<UsuarioSemAcessoLaboratorio[]> => {

    const response = await authFetch(
        `${SMARTCARD_API_BASE}/api/usuario_sem_acesso_laboratorio/${encodeURIComponent(horaInicial)}/${encodeURIComponent(horaFinal)}/${encodeURIComponent(categoriaUsuario)}/`,
        {
            method: "GET",
        }
    );

    if (!response.ok) {
        throw new Error(`Erro ao buscar usuários sem acesso: ${response.status}`);
    }

    return response.json() as Promise<UsuarioSemAcessoLaboratorio[]>;
};
