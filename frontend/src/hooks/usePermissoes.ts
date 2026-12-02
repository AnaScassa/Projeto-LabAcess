import { useEffect, useState } from "react";
import { verificarPermissoes } from "../services/verificarPermissoes";

export function usePermissoes() {
  const [isSuperuser, setIsSuperuser] = useState(false);

  useEffect(() => {
    let ativo = true;

    void verificarPermissoes().then(({ is_superuser }) => {
      if (ativo) {
        setIsSuperuser(is_superuser);
      }
    }).catch((erro: unknown) => {
      console.error("Erro ao verificar permissões do usuário:", erro);
      if (ativo) {
        setIsSuperuser(false);
      }
    });

    return () => {
      ativo = false;
    };
  }, []);

  return { isSuperuser };
}
