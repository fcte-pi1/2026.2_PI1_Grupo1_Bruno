# Verificacao da publicacao de bancada

Em 02/12/2026, foram reproduzidos 56 testes MicroPython, o teste C++ do
diagnostico Arduino e a compilacao para ESP32-S3 N8R2. Todos terminaram com
codigo zero. O teste C++ foi corrigido para respeitar o sensor B desativado.

Os arquivos de texto registram as saidas; `resumo.json` organiza os resultados.
`arquivos-publicados.json` relaciona os arquivos importados da bancada e seus
SHA256. Nao inclui arquivos novos de documentacao e configuracao de publicacao.

Nao houve gravacao nem teste de movimento nesta verificacao para Git. O relato
de parada definitiva no modo continuo continua sem causa identificada. Estes
resultados de software nao comprovam autonomia fisica no labirinto.
