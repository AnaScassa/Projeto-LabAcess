import { useEffect, useState } from "react";
import { verificarPermissoes } from "../services/verificarPermissoes";

export function usePermissoes() {
  const [isSuperuser, setIsSuperuser] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let ativo = true;

    void verificarPermissoes().then(({ is_superuser }) => {
      if (ativo) {
        setIsSuperuser(is_superuser === true);
      }
    }).catch((erro: unknown) => {
      console.error("Erro ao verificar permissões do usuário:", erro);
      if (ativo) {
        setIsSuperuser(false);
      }
    }).finally(() => {
      if (ativo) {
        setLoading(false);
      }
    });

    return () => {
      ativo = false;
    };
  }, []);

  return { isSuperuser, loading };
}
