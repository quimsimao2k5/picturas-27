#import "../componentes.typ": *

= Preparação para produção

*Validação.* As opções são verificadas duas vezes: no `projects`, ao guardar, pré-visualizar e aplicar, e no worker, que não confia na mensagem. Cada causa de erro tem um código próprio (2000 a 2011 nos vídeos, 22xx e 23xx nos novos serviços de imagem) e uma mensagem para o utilizador.

*Falhas.* O resultado só substitui o ficheiro final depois de completo, por isso uma falha não deixa ficheiros parciais. A mensagem só é confirmada no fim. Os cenários foram provocados na VM:

#tab-junta([Falhas provocadas e comportamento observado], tabela(colunas: (1.6fr, 3fr),
  [Falha provocada], [Resultado],
  [Worker morto 3 vezes seguidas], [Erro mostrado ao utilizador e todas as operações devolvidas],
  [Worker morto uma vez], [Vídeo entregue à segunda tentativa],
  [Memória limitada a 150 MB], [Esse vídeo falha com erro, e o worker continua a trabalhar],
  [RabbitMQ reiniciado], [Antes da correção, `project_queue` ficava sem consumidores; agora volta a ligar-se],
))

*Limites.* Cada worker tem 3 GB de memória. O tempo máximo por vídeo cresce com a duração e a resolução: 600 s + 4 × duração × (píxeis ÷ 720p, no mínimo 1), até 2 horas.

*Configuração e deployment.* Tudo está no `docker-compose.yaml`, com valores por omissão que funcionam sem `.env`. As novas variáveis são `VIDEO_QUEUE`, `VIDEO_MAX_JOB_SECONDS` e `VIDEO_FAST_REPLICAS`, `VIDEO_SUBTITLES_REPLICAS` e `VIDEO_VISION_REPLICAS`. Os workers de vídeo têm _health check_ (um ficheiro atualizado pelo ciclo principal, também durante o processamento) e 15 s para terminar com ordem. Não foi acrescentado nenhum segredo ao código. A pasta `cloud/` permite instalar a aplicação numa VM do Google Cloud, sem portas públicas e com paragem automática.

*Registo.* O worker regista, por mensagem, as ferramentas, o motivo de cada falha, os cancelamentos e a duração. As devoluções de quota falhadas também ficam no log.

*Documentação.* O `README.md` descreve a utilização e as limitações, o `AGENTS.md` as regras internas, e o `AUTHORS.md` credita as equipas de origem.

*O que faltaria para uma instalação real:*
- substituir os certificados internos expirados e retirar os segredos que já estavam no repositório de base;
- escalar para várias máquinas, o que obriga a trocar o volume partilhado pelo armazenamento S3;
- métricas e alertas sobre o tamanho das filas e o tempo de processamento;
- validar a deteção com um conjunto anotado e representativo, antes de prometer anonimização para efeitos do RGPD;
- verificar a duração e o tamanho no browser: hoje, um vídeo acima do limite só é recusado depois de enviado.
