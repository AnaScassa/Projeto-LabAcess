import { Fragment, useEffect, useMemo, useState } from "react";
import { Bar } from "react-chartjs-2";
import { BarElement, CategoryScale, Chart as ChartJS, Legend, LinearScale, Title, Tooltip, type TooltipItem } from "chart.js";
import Menu from "../components/style/Menu";
import { buscarAnaliseAcessos, type AnaliseAcessos } from "../services/analiseAcessos";

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

const TODOS_DIAS_SEMANA = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"];
const HORAS_EXIBIDAS = Array.from({ length: 14 }, (_, indice) => indice + 6);
const CATEGORIA_SEM_CADASTRO = "__sem_categoria__";
const CATEGORIA_ALUNO_NUMERICA = "__aluno_numerico__";
const COR_SEM_UTILIZACAO = "#f1f3f5";
const CORES_CALOR = ["#e5efff", "#b8d5ff", "#78b5f8", "#3b91e5", "#0d6efd"];

function formatarDataLocal(data: Date) {
  const ano = data.getFullYear();
  const mes = String(data.getMonth() + 1).padStart(2, "0");
  const dia = String(data.getDate()).padStart(2, "0");
  return `${ano}-${mes}-${dia}`;
}

function formatarCategoria(categoria: string) {
  if (categoria === CATEGORIA_SEM_CADASTRO) return "Sem categoria";
  if (categoria === CATEGORIA_ALUNO_NUMERICA) return "Aluno";
  return categoria;
}

function formatarMinutos(minutos: number) {
  return minutos.toLocaleString("pt-BR", { maximumFractionDigits: 2 });
}

export default function AnaliseUtilizacao() {
  const agora = new Date();
  const hoje = formatarDataLocal(agora);
  const primeiroDiaDoMes = formatarDataLocal(new Date(agora.getFullYear(), agora.getMonth(), 1));
  const [analise, setAnalise] = useState<AnaliseAcessos | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [tentativa, setTentativa] = useState(0);
  const [dataInicio, setDataInicio] = useState(primeiroDiaDoMes);
  const [dataFim, setDataFim] = useState(hoje);
  const [portaSelecionada, setPortaSelecionada] = useState("");
  const [categoriaSelecionada, setCategoriaSelecionada] = useState("");

  const periodoInvalido = Boolean(dataInicio && dataFim && dataInicio > dataFim);

  useEffect(() => {
    let ativo = true;

    async function carregarDados() {
      if (periodoInvalido) {
        setErro(null);
        setCarregando(false);
        return;
      }

      setCarregando(true);
      setErro(null);

      try {
        const resultado = await buscarAnaliseAcessos(dataInicio, dataFim);
        if (ativo) setAnalise(resultado);
      } catch (error) {
        console.error("Erro ao carregar dados da análise de utilização:", error);
        if (ativo) {
          setErro(error instanceof Error ? error.message : "Não foi possível carregar a análise de utilização.");
        }
      } finally {
        if (ativo) setCarregando(false);
      }
    }

    void carregarDados();
    return () => {
      ativo = false;
    };
  }, [dataFim, dataInicio, periodoInvalido, tentativa]);

  const portas = analise?.portas ?? [];
  const categorias = useMemo(() => {
    const valores = new Set(portas.flatMap((porta) => porta.categorias.map((categoria) => categoria.categoria)));
    return [...valores].sort((a, b) =>
      formatarCategoria(a).localeCompare(formatarCategoria(b), "pt-BR", { sensitivity: "base" }),
    );
  }, [portas]);

  const matrizesSelecionadas = useMemo(() => {
    const portasFiltradas = portas.filter((porta) => !portaSelecionada || porta.porta === portaSelecionada);
    return portasFiltradas.flatMap((porta) => {
      if (!categoriaSelecionada) return [porta.minutos_por_dia_semana];
      const categoria = porta.categorias.find((item) => item.categoria === categoriaSelecionada);
      return categoria ? [categoria.minutos_por_dia_semana] : [];
    });
  }, [categoriaSelecionada, portaSelecionada, portas]);

  const indicadores = useMemo(() => {
    const minutosPorDia = Array.from({ length: 7 }, () => 0);
    const minutosPorHora = Array.from({ length: 24 }, () => 0);
    const mapaCalor = Array.from({ length: 7 }, () => Array.from({ length: 24 }, () => 0));

    matrizesSelecionadas.forEach((matriz) => {
      matriz.forEach((horas, dia) => {
        horas.forEach((minutos, hora) => {
          mapaCalor[dia][hora] += minutos;
          minutosPorDia[dia] += minutos;
          minutosPorHora[hora] += minutos;
        });
      });
    });

    const minutosPorPorta = portas
      .filter((porta) => !portaSelecionada || porta.porta === portaSelecionada)
      .map((porta) => {
        const categoria = categoriaSelecionada
          ? porta.categorias.find((item) => item.categoria === categoriaSelecionada)
          : null;
        const totalMinutos = categoriaSelecionada
          ? categoria?.total_minutos ?? 0
          : porta.total_minutos;
        return [porta.porta, totalMinutos] as const;
      })
      .sort(([nomeA, minutosA], [nomeB, minutosB]) =>
        minutosB - minutosA || nomeA.localeCompare(nomeB, "pt-BR"),
      );

    const diaMaisMovimentado = minutosPorDia.reduce<number | null>(
      (maior, minutos, indice) => minutos > 0 && (maior === null || minutos > minutosPorDia[maior]) ? indice : maior,
      null,
    );
    const horarioDePico = minutosPorHora.reduce<number | null>(
      (maior, minutos, indice) => minutos > 0 && (maior === null || minutos > minutosPorHora[maior]) ? indice : maior,
      null,
    );
    const valoresCalorOrdenados = mapaCalor
      .flatMap((linha) => linha.slice(6, 20))
      .filter((minutos) => minutos > 0)
      .sort((a, b) => a - b);

    return {
      minutosPorDia,
      minutosPorHora,
      mapaCalor,
      minutosPorPorta,
      diaMaisMovimentado,
      horarioDePico,
      totalMinutos: minutosPorDia.reduce((total, minutos) => total + minutos, 0),
      valoresCalorOrdenados,
    };
  }, [categoriaSelecionada, matrizesSelecionadas, portaSelecionada, portas]);

  const dadosGraficoDias = {
    labels: TODOS_DIAS_SEMANA,
    datasets: [{label: "Minutos", data: indicadores.minutosPorDia, backgroundColor: "#17a2b8", borderRadius: 5}],
  };
  const opcoesGraficoDias = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: { callbacks: { label: (context: TooltipItem<"bar">) => `${formatarMinutos(context.parsed.y ?? 0)} minutos` } },
    },
    scales: {
      y: { beginAtZero: true, ticks: { precision: 0 } },
    },
  };

  return (
    <div className="wrapper">
      <Menu />
      <div className="content-wrapper">
        <div className="px-4 pt-3 pb-2">
          <div className="icon-dashboard d-flex align-items-center">
            <i className="fas fa-chart-line text-primary me-2" style={{ fontSize: "35px" }}></i>
            <h2 className="mb-0 fw-semibold text-dark">Análise de Utilização</h2>
          </div>
          <small className="text-secondary">Estatísticas de utilização e movimentação do laboratório</small>
        </div>

        <section className="content px-4 pt-2 pb-4">
          <div className="card border-0 border-top border-primary rounded-3 shadow-sm overflow-hidden m-0">
            <div className="card-header bg-white border-bottom px-4 py-3">
              <div className="d-flex align-items-center">
                <i className="fas fa-filter text-primary me-2"></i>
                <h5 className="mb-0 fw-semibold text-dark">Filtros de consulta</h5>
              </div>
              <small className="text-secondary">Filtre os minutos de permanência por período, porta e categoria de usuário</small>
            </div>
            <div className="card-body px-4 py-4">
              <div className="row g-3">
                <div className="col-12 col-md-6 col-xl-3">
                  <label htmlFor="analise-data-inicio" className="form-label mb-1 fw-semibold text-secondary">Data inicial</label>
                  <input id="analise-data-inicio" type="date" className="form-control" max={hoje}
                    value={dataInicio} onChange={(event) => setDataInicio(event.target.value)} />
                </div>
                <div className="col-12 col-md-6 col-xl-3">
                  <label htmlFor="analise-data-fim" className="form-label mb-1 fw-semibold text-secondary">Data final</label>
                  <input id="analise-data-fim" type="date" className="form-control" max={hoje}
                    value={dataFim} onChange={(event) => setDataFim(event.target.value)} />
                </div>
                <div className="col-12 col-md-6 col-xl-3">
                  <label htmlFor="analise-porta" className="form-label mb-1 fw-semibold text-secondary">Porta</label>
                  <select id="analise-porta" className="form-control" value={portaSelecionada}
                    onChange={(event) => setPortaSelecionada(event.target.value)}>
                    <option value="">Todas as portas</option>
                    {portas.map((porta) => <option key={porta.porta} value={porta.porta}>{porta.porta}</option>)}
                  </select>
                </div>
                <div className="col-12 col-md-6 col-xl-3">
                  <label htmlFor="analise-categoria" className="form-label mb-1 fw-semibold text-secondary">Categoria do usuário</label>
                  <select id="analise-categoria" className="form-control" value={categoriaSelecionada}
                    onChange={(event) => setCategoriaSelecionada(event.target.value)}>
                    <option value="">Todas as categorias</option>
                    {categorias.map((categoria) => (
                      <option key={categoria} value={categoria}>{formatarCategoria(categoria)}</option>
                    ))}
                  </select>
                </div>
              </div>
              {periodoInvalido && (
                <div className="alert alert-warning mt-3 mb-0" role="alert">
                  A data inicial não pode ser posterior à data final.
                </div>
              )}
            </div>
          </div>
        </section>

        <section className="content px-4 pb-4">
          {periodoInvalido ? null : carregando ? (
            <div className="card border-0 rounded-3 shadow-sm">
              <div className="card-body text-center text-secondary py-5" role="status">Carregando dados de utilização...</div>
            </div>
          ) : erro ? (
            <div className="alert alert-danger d-flex flex-column flex-sm-row align-items-sm-center justify-content-between gap-3" role="alert">
              <span>{erro}</span>
              <button type="button" className="btn btn-outline-danger align-self-start align-self-sm-center"
                onClick={() => setTentativa((valor) => valor + 1)}>Tentar novamente</button>
            </div>
          ) : (
            <>
              {indicadores.totalMinutos === 0 && !periodoInvalido && (
                <div className="alert alert-light border text-secondary" role="status">
                  Nenhum intervalo completo de permanência foi encontrado para os filtros selecionados.
                </div>
              )}

              <div className="row g-3 mb-4">
                <div className="col-12 col-sm-6 col-xl-3">
                  <div className="card border-0 border-top border-primary rounded-3 shadow-sm h-100">
                    <div className="card-body">
                      <small className="text-secondary d-block mb-1">Tempo total</small>
                      <span className="fs-4 fw-semibold text-dark">{formatarMinutos(indicadores.totalMinutos)} min</span>
                      <small className="text-secondary d-block">Minutos de permanência</small>
                    </div>
                  </div>
                </div>
                <div className="col-12 col-sm-6 col-xl-3">
                  <div className="card border-0 border-top border-info rounded-3 shadow-sm h-100">
                    <div className="card-body">
                      <small className="text-secondary d-block mb-1">Dia com mais permanência</small>
                      <span className="fs-5 fw-semibold text-dark">
                        {indicadores.diaMaisMovimentado === null ? "—" : TODOS_DIAS_SEMANA[indicadores.diaMaisMovimentado]}
                      </span>
                      <small className="text-secondary d-block">
                        {indicadores.diaMaisMovimentado === null ? "Sem dados" : `${formatarMinutos(indicadores.minutosPorDia[indicadores.diaMaisMovimentado])} min`}
                      </small>
                    </div>
                  </div>
                </div>
                <div className="col-12 col-sm-6 col-xl-3">
                  <div className="card border-0 border-top border-warning rounded-3 shadow-sm h-100">
                    <div className="card-body">
                      <small className="text-secondary d-block mb-1">Horário de pico</small>
                      <span className="fs-5 fw-semibold text-dark">
                        {indicadores.horarioDePico === null ? "—" : `${String(indicadores.horarioDePico).padStart(2, "0")}:00–${String(indicadores.horarioDePico).padStart(2, "0")}:59`}
                      </span>
                      <small className="text-secondary d-block">
                        {indicadores.horarioDePico === null ? "Sem dados" : `${formatarMinutos(indicadores.minutosPorHora[indicadores.horarioDePico])} min`}
                      </small>
                    </div>
                  </div>
                </div>
                <div className="col-12 col-sm-6 col-xl-3">
                  <div className="card border-0 border-top border-success rounded-3 shadow-sm h-100">
                    <div className="card-body">
                      <small className="text-secondary d-block mb-1">Porta com mais permanência</small>
                      <span className="fs-5 fw-semibold text-dark">{indicadores.minutosPorPorta[0]?.[0] ?? "—"}</span>
                      <small className="text-secondary d-block">
                        {indicadores.minutosPorPorta[0] ? `${formatarMinutos(indicadores.minutosPorPorta[0][1])} min` : "Sem dados"}
                      </small>
                    </div>
                  </div>
                </div>
              </div>

              <div className="row g-4 mb-4">
                <div className="col-12">
                  <div className="card border-0 border-top border-primary rounded-3 shadow-sm h-100">
                    <div className="card-header bg-white border-bottom px-4 py-3">
                      <h5 className="mb-0 fw-semibold text-dark">Minutos de permanência por dia da semana</h5>
                      <small className="text-secondary">Tempo acumulado dentro dos intervalos selecionados</small>
                    </div>
                    <div className="card-body" style={{ height: "290px" }}>
                      <Bar data={dadosGraficoDias} options={opcoesGraficoDias} />
                    </div>
                  </div>
                </div>
              </div>

              <div className="row g-4 mb-4">
                <div className="col-12">
                  <div className="card border-0 border-top border-primary rounded-3 shadow-sm h-100">
                    <div className="card-header bg-white border-bottom px-4 py-3">
                      <h5 className="mb-0 fw-semibold text-dark">Mapa de calor de utilização</h5>
                      <small className="text-secondary">Minutos por dia e hora; passe sobre um quadrado para ver o total</small>
                    </div>
                    <div className="card-body py-3">
                      <div className="w-100">
                        <div style={{display: "grid", gridTemplateColumns: "38px repeat(14, minmax(0, 1fr))", columnGap: "2px", rowGap: "4px", width: "100%"}}>
                          <span />
                          {HORAS_EXIBIDAS.map((hora) => (
                            <span key={hora} className="text-center text-secondary" title={`${String(hora).padStart(2, "0")}:00`} 
                              aria-label={`${String(hora).padStart(2, "0")}:00`} style={{ fontSize: "8px", lineHeight: "14px", minWidth: 0, whiteSpace: "nowrap" }}> 
                                {String(hora).padStart(2, "0")}h
                            </span>
                          ))}
                          {TODOS_DIAS_SEMANA.map((dia, indiceDia) => (
                            <Fragment key={dia}>
                              <span className="text-secondary" title={`${dia}: ${formatarMinutos(indicadores.minutosPorDia[indiceDia])} minutos`} style={{ fontSize: "10px", lineHeight: "15px" }}>
                                {dia.slice(0, 3)}
                              </span>
                              {HORAS_EXIBIDAS.map((hora) => {
                                const minutos = indicadores.mapaCalor[indiceDia][hora];
                                const posicao = indicadores.valoresCalorOrdenados.indexOf(minutos);
                                const intensidade = minutos <= 0 || posicao < 0
                                  ? -1 : Math.min(4, Math.floor(posicao / indicadores.valoresCalorOrdenados.length * 5));
                                return (
                                  <span key={`${dia}-${hora}`} title={`${dia}, 
                                    ${String(hora).padStart(2, "0")}:00–${String(hora).padStart(2, "0")}:59: ${formatarMinutos(minutos)} minutos`}
                                    aria-label={`${dia}, ${hora} horas: ${formatarMinutos(minutos)} minutos`}
                                    style={{display: "block", minWidth: 0, height: "22px", borderRadius: "2px", 
                                      backgroundColor: intensidade < 0 ? COR_SEM_UTILIZACAO : CORES_CALOR[intensidade],
                                      outline: "1px solid rgba(27, 31, 35, 0.08)",
                                    }}
                                  />
                                );
                              })}
                            </Fragment>
                          ))}
                        </div>
                        <div className="d-flex align-items-center justify-content-end gap-1 mt-2 text-secondary" aria-label="Legenda de intensidade">
                          <small className="mr-1" style={{ fontSize: "10px" }}>Menos</small>
                          {CORES_CALOR.map((cor) => (
                            <span key={cor} className="mr-1"
                              style={{width: "10px", height: "10px", borderRadius: "2px", backgroundColor: cor, outline: "1px solid rgba(27, 31, 35, 0.04)"}}
                            />
                          ))}
                          <small style={{ fontSize: "10px" }}>Mais</small>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
