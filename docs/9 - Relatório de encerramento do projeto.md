# Relatório de encerramento do projeto

## Resumo executivo

O projeto MicroPreá teve como objetivo desenvolver um robô autônomo do tipo micromouse, capaz de explorar labirintos, identificar paredes e encontrar a saída sem intervenção humana. A proposta incluiu a construção de um protótipo compacto, o controle de deslocamento e orientação e um sistema de telemetria para acompanhar e armazenar dados de execução. Os principais requisitos envolveram a adequação às dimensões das células do labirinto, a alimentação dos componentes, a leitura de obstáculos, a estimativa de posição e a tomada de decisão embarcada.

Foi fabricado um chassi de 7 × 8 cm, modelado em CAD e impresso em PETG, após ajustes de geometria e acomodação dos componentes. A solução adotou uma ESP32-S3, dois motores N20 com encoders, ponte H ZS-H2, sensores ultrassônicos HC-SR04, conversor de nível BSS138, bateria LiPo 2S e dois conversores de tensão. A arquitetura previu quatro sensores ultrassônicos; na configuração final de bancada, o programa embarcado foi adaptado para trabalhar com três sensores ativos, devido à ausência de leitura confiável no quarto canal.

O desenvolvimento computacional utilizou MicroPython na placa e Python na aplicação de monitoramento, com painel web em NiceGUI e armazenamento em SQLite. Foram implementados módulos de planejamento de rotas por Flood Fill, exploração por busca em profundidade (DFS), estimativa de deslocamento por encoders, comunicação serial e TCP e registros de telemetria em JSON. Os testes no computador registraram 260 casos aprovados nos grupos concluídos e, em uma campanha distinta, 79 testes locais aprovados para o programa autônomo de bancada. Esses resultados demonstram o funcionamento dos módulos nos cenários testados, sem equivaler à comprovação do percurso físico completo.

O projeto foi concluído e avaliado, com a fabricação do protótipo, ensaios dos componentes e gravação de uma versão de bancada na ESP32-S3. A integração exigiu adaptações de pinagem, acionamento dos motores e leitura dos sensores. Ao encerramento, não havia comprovação de navegação autônoma completa no labirinto com a versão final, nem de sua integração contínua com o painel de telemetria. O gasto total foi de R$ 1.046,11, frente ao orçamento e à arrecadação de R$ 1.020,00, resultando em um excedente de R$ 26,11, equivalente a 2,56% do orçamento.

## Discussão de resultados

O desenvolvimento mostrou que o desempenho do robô depende da compatibilidade entre suas dimensões, montagem, alimentação, sensoriamento e lógica de controle. Os ajustes sucessivos no modelo CAD permitiram obter um chassi adequado à proposta, mas evidenciaram a importância de conferir encaixes, folgas e interferências antes da fabricação. A definição antecipada da posição dos componentes e da passagem dos cabos pode reduzir alterações posteriores, novas impressões e desperdício de material.

Os ensaios de bancada registraram resultados positivos na inicialização da ESP32-S3, comunicação serial, alimentação, conversão de níveis lógicos, leitura de sensores e encoders, acionamento dos motores e funcionamento dos rádios. Os testes 3.1 a 3.13 constam como aprovados nos registros de ensaio. Também foi informada a realização posterior da validação dos sensores e do teste de parada por obstáculo, mas sem o detalhamento das medidas e dos critérios obtidos. Assim, os resultados disponíveis sustentam o avanço na montagem e no funcionamento dos componentes, mas não demonstram, isoladamente, a confiabilidade do robô durante um percurso completo.

Na integração física, surgiram diferenças em relação ao comportamento observado em simulação: inversões de fiação e de sentido dos motores, mudanças de pinagem, instabilidade no quarto canal ultrassônico, interferências acústicas e patinagem. Para lidar com essas condições, a versão de bancada passou a utilizar pulsos temporizados de movimento, medições com os motores parados, filtragem por mediana, rotinas de recuperação, proteção por watchdog e memória aproximada da trajetória a partir dos encoders. Essas adaptações permitiram avançar nos ensaios, embora não substituam a calibração necessária para controlar deslocamentos e giros com precisão.

Os registros correspondem a etapas e versões diferentes do desenvolvimento. A revisão de integração de 24/11/2026 ainda apontava a ausência de execução do novo programa na placa; os registros posteriores relatam a gravação e os ajustes do programa autônomo de bancada até 02/12/2026. Esse avanço não comprova a integração final com o Flood Fill e a telemetria ao vivo, que permaneceu em aberto. A experiência reforçou a necessidade de identificar, em cada ensaio, a versão executada, a montagem utilizada, os parâmetros de calibração e as condições do teste.

### Planejado x realizado

| **Item** | **Planejado** | **Realizado** |
|:------:|-----------------|---------------|
| Objetivos | Construir um robô compacto capaz de solucionar três labirintos sem intervenção humana, com percepção de obstáculos, controle de movimento e acompanhamento por telemetria. | Foram entregues o protótipo físico, módulos de navegação e monitoramento e uma versão embarcada adaptada aos ensaios de bancada. Houve resultados positivos em testes de componentes e simulação, mas não foi comprovada a conclusão autônoma dos três labirintos nem o monitoramento contínuo da versão final pelo painel. |
| Prazos | Desenvolver os módulos entre setembro e outubro de 2026, realizar a integração em novembro e concluir o protótipo e sua validação até 28/11/2026, com apresentação prevista para 02/12/2026. | A modelagem e a fabricação do chassi, assim como os módulos de planejamento, telemetria e calibração, foram concluídas nos prazos previstos. Os ajustes de integração e a preparação da versão embarcada estenderam-se até 02/12/2026, sem tempo suficiente para concluir a validação contínua em pista. |
| Orçamento | Destinar R$ 1.020,00 às despesas do projeto, conforme o orçamento registrado na planilha de controle de gastos. | Foram arrecadados R$ 1.020,00 e gastos R$ 1.046,11. O gasto excedeu o orçamento em R$ 26,11 (2,56%), com saldo final de -R$ 26,11. |
| Escopo | Integrar chassi, alimentação, quatro sensores ultrassônicos, motores com encoders, planejamento de rotas e controle embarcado a uma aplicação de telemetria, histórico e visualização do percurso. | Foram produzidos o chassi em PETG, a montagem eletrônica, os módulos de planejamento, a aplicação de telemetria e ferramentas de diagnóstico e calibração. A versão final de bancada operou com três sensores ativos e controle por pulsos temporizados. A unificação com o Flood Fill e a telemetria ao vivo, a visualização de mapa e replay e a validação completa em pista não foram concluídas. |

O fechamento financeiro considera os 21 lançamentos de compras registrados na planilha **PI1_transparencia.xlsx**, nas abas **Compras** e **Contribuições**. Os valores desse controle substituem as estimativas e os registros de gastos anteriores para fins deste relatório.

| **Indicador financeiro** | **Valor** |
|-------------------------|----------:|
| Orçamento | R$ 1.020,00 |
| Total arrecadado | R$ 1.020,00 |
| Total gasto | R$ 1.046,11 |
| Saldo final | -R$ 26,11 |

O excedente de R$ 26,11 corresponde à diferença entre o total gasto e o orçamento. O percentual de 2,56% foi calculado sobre o orçamento de R$ 1.020,00 e arredondado para duas casas decimais.

### Recomendações para projetos futuros

Recomenda-se iniciar o desenvolvimento com uma definição conjunta das dimensões, da posição dos componentes, das conexões elétricas e dos requisitos de movimento. O modelo CAD deve considerar os componentes efetivamente adquiridos, a fixação dos motores e sensores, a passagem de cabos e o acesso para manutenção. A revisão desses pontos antes da impressão tende a reduzir retrabalho e custos de fabricação.

A montagem deve ser validada progressivamente, começando pela alimentação e pelos sinais elétricos, seguindo para sensores e motores e, depois, para deslocamentos, giros e navegação. A pinagem, os sentidos de rotação e o comportamento da ponte H precisam permanecer documentados e alinhados ao programa embarcado. Mudanças na montagem devem ser acompanhadas de atualização dos registros e repetição dos testes afetados.

Também se recomenda reservar tempo no cronograma para ensaios frequentes com a placa e no labirinto, incluindo testes automatizados conectados ao equipamento real. A simulação deve ser complementada por medições de distância de parada, contagens dos encoders por milímetro, precisão dos giros, aderência das rodas e repetibilidade dos percursos. A alimentação deve ser caracterizada durante partida, reversão e movimento contínuo, com registro de tensão, corrente, aquecimento e autonomia.

Para reduzir a distância entre os módulos testados no computador e a execução na placa, recomenda-se manter uma versão integrada de referência, com identificação de cada gravação e registros de execução. Os testes de comunicação devem abranger os sistemas operacionais utilizados, e o painel deve ser verificado por testes de ponta a ponta em navegador. A avaliação de sensores menos sujeitos à interferência acústica ou de sua combinação com uma unidade de medição inercial pode orientar melhorias de percepção e localização.

Por fim, o planejamento financeiro deve prever margem para substituições e novas fabricações. O registro das compras e dos serviços deve ser atualizado ao longo do projeto, permitindo comparar o gasto efetivo com o previsto e justificar as variações antes do encerramento.

### Questões em aberto

As questões abaixo registram limitações da solução entregue e pontos para uma eventual continuidade do desenvolvimento:

- **Navegação e estabilidade:** investigar as paradas definitivas observadas em execução contínua e validar a versão final no labirinto, com registro de percurso, intervenções, colisões e repetibilidade. A memória aproximada de trajetória ainda precisa ser avaliada nessas condições.
- **Sensoriamento e calibração:** restabelecer ou substituir o quarto canal ultrassônico, associado aos GPIOs 37/38, e concluir a calibração dos encoders de ambas as rodas. Permanecem necessárias a determinação de contagens por milímetro, a calibração dos giros de 90° e a medição das folgas e distâncias de parada.
- **Configuração e alimentação:** confirmar a variante exata da ESP32-S3 e a compatibilidade dos periféricos utilizados, documentar os níveis elétricos dos sinais e caracterizar a alimentação sob carga. A função do botão ligado à alimentação da protoboard precisa ser esclarecida, pois essa ligação não corresponde à indicação de GPIO 0/BOOT presente no programa.
- **Integração e monitoramento:** unificar o programa de bancada, o planejamento por Flood Fill e a publicação de telemetria em tempo real. Permanecem em aberto a visualização de mapa, trajetória e replay, o cálculo validado de consumo e percentual de bateria, a resolução dos testes de comunicação interrompidos por tempo limite e a execução dos testes de ponta a ponta no navegador.
- **Otimização do protótipo:** avaliar a redução do volume do carrinho a partir de uma disposição mais compacta dos componentes, preservando folgas, acesso às conexões e condições adequadas de funcionamento.
- **Registros de encerramento:** complementar as evidências da validação dos sensores e da parada por obstáculo, com condições e medidas dos ensaios.

## Conclusões

O MicroPreá resultou em um protótipo compacto, com chassi fabricado por impressão 3D, componentes montados e testados e uma base de programas para navegação, diagnóstico e monitoramento. O grupo avançou na construção e nos ensaios de bancada, adaptando a solução às condições encontradas durante a integração. A validação completa da navegação no labirinto e da telemetria da versão final, entretanto, não foi concluída, o que limita a comprovação do atendimento integral aos objetivos iniciais.

As principais lições foram a necessidade de definir e verificar as interfaces desde o início, conferir a montagem antes da fabricação, testar continuamente no ambiente real e manter os registros técnicos e financeiros atualizados. O prolongamento dos ajustes até a data prevista para apresentação e o gasto acima do orçamento reforçam a importância de reservar tempo e recursos para integração, calibração e correções. O encerramento reúne as entregas realizadas e os aprendizados do grupo, deixando identificadas as melhorias necessárias para dar continuidade ao protótipo.
