#import "../componentes.typ": *

#set heading(numbering: "A.1.")
#counter(heading).update(0)

= Instruções de execução

== Lançar a aplicação

São necessários Docker com Compose, cerca de 15 GB de disco e 8 GB de memória. A primeira construção demora entre 15 e 30 minutos.

```bash
docker compose up -d --build
```

Abrir `https://localhost:8080` e aceitar o certificado autoassinado. As ferramentas novas estão na barra lateral do editor: _Remove silences_ (projetos com vídeo), _Hide faces and plates_ e _Reframe_. Em `samples/video/` há vídeos para experimentar.

Se já existir uma instalação antiga na mesma máquina, é preciso limpar primeiro os volumes, *o que apaga os dados*: `docker compose down -v --remove-orphans`.

== Correr os testes

```bash
# Worker de vídeo e serviços de imagem (Python 3.11+ e ffmpeg no PATH)
cd Tools/video
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q tests

# Orquestrador (na raiz do repositório)
docker compose run --rm --no-deps projects sh -c "node --test tests/*.test.js"

# Ponta a ponta, com a aplicação a correr (cerca de 7 minutos)
pip install -r tests/e2e/requirements.txt
python -m pytest -q tests/e2e
```

Dentro do contentor, um dos testes do orquestrador é ignorado, porque precisa do ficheiro de configuração do RabbitMQ, que não faz parte da imagem.

= Pedidos relevantes ao agente

Transcrição de alguns pedidos, pela ordem em que foram feitos e com a grafia original.

#tab([Pedidos do autor que determinaram o trabalho], tabela(colunas: (0.8fr, 3.4fr, 1.6fr),
  [Data], [Pedido], [Efeito],
  [30/12, 19:12], ["o código que estás a ver é da fase 2 do meu grupo, o suposto agora é voltar à fase 1 (ao repositorio base da uc) e a partir daí construir"], [Commit de partida],
  [30/12, 19:51], ["na fase 2 viu-se que um worker só de videos era muito fraco [...] se calhar era algo que podia-se fazer, mas quero que confirmes se o enunciado permite isso"], [Origem da DA-01],
  [30/12, 19:58], ["quero te perguntar se a ideia da divisão é sequer a melhor possível? Que outros tipos de estratégias é que podem haver"], [Alternativas da DA-01],
  [30/12, 20:08], ["Quero prós e contras de kubernetes e também se é possível cruzar kubernetes com serverless com gpu"], [Alternativa _(c)_ da DA-01],
  [30/12, 20:17], ["sim faz sentido, começa pelas três filas"], [Aprovação da DA-01],
  [31/12, 00:13], ["é normal que ao carregar um novo video aquilo demore bue tempo?"], [Envio mais rápido e correção do `trim`],
  [31/12, 01:04], ["ambas funcionam bem com dois videos que fiz download"], [Validação das duas primeiras funcionalidades],
  [31/12, 09:43], ["concordo com a proposta, começa o reframe"], [Aprovação do UC-F3-03],
))

= Glossário

#tabela(colunas: (4cm, 1fr),
  [Termo], [Definição],
  [Fila quorum], [Fila do RabbitMQ que conta as entregas de cada mensagem e a retira ao fim de um limite.],
  [_Fanout_], [Tipo de _exchange_ que entrega cada mensagem a todos os que estão a ouvir.],
  [Lote], [Aplicação do pipeline a todos os media do projeto.],
  [Percurso], [Sequência de posições do mesmo rosto ou da mesma matrícula ao longo do vídeo.],
  [Pipeline], [Lista ordenada de ferramentas de um projeto.],
  [Plano], [Parte do vídeo entre duas mudanças de câmara.],
  [`Run`], [Registo do que uma execução pagou, até os resultados serem entregues.],
  [Worker], [Serviço que recebe trabalho de uma fila e o processa.],
)
