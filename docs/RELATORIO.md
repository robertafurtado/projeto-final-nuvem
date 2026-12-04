# Relatório - Projeto final de Computação em Nuvem

Aluna: Roberta Albuquerque de Sá Furtado - 22552916
Trabalho individual.

## Links

- Repositório: https://github.com/robertafurtado/projeto-final-nuvem
- Aplicação: http://3.144.118.219:8000/ (a porta 8000 está liberada só para o meu IP, se precisar acessar é só me passar o IP que eu libero)
- Primeiro deploy com os quatro jobs verdes: https://github.com/robertafurtado/projeto-final-nuvem/actions/runs/47237728728
- Segundo deploy, usado no teste de persistência: https://github.com/robertafurtado/projeto-final-nuvem/actions/runs/47238966576

## O que eu fiz

Segui o roteiro do professor e não mudei nada no código nem no `ci.yml`.

1. Copiei os arquivos do template para o meu repositório e criei o ambiente `DES`.
2. Criei o ECR privado `projeto-final-nuvem` com tags Mutable.
3. Criei a EC2 `nuvem-app` (Ubuntu Server 26.04 LTS x86, t3.micro, gp3 de 8 GiB, IP público 3.144.118.219) e instalei o Docker e o curl. Testei `docker ps` sem sudo.
4. Criei o RDS `nuvem-db`: PostgreSQL 16.16, Single-AZ, db.t4g.micro, gp3 de 20 GiB, autenticação por senha, usuário `postgres`, banco inicial `tarefas` e sem acesso público.
5. Gerei no meu computador um par de chaves ed25519 só para o deploy, coloquei a pública no `authorized_keys` do ubuntu e testei o SSH com ela.
6. Peguei a chave do host da EC2 para o `EC2_SSH_KNOWN_HOSTS` e conferi a impressão digital com o system log da instância no console (SHA256:zp64M3Zje9T2...rVmDA, bateu).
7. Cadastrei os secrets e as 8 variables no ambiente `DES` e rodei o workflow na main.

## Coisas que ficaram diferentes do roteiro

- O crédito do meu Learner Lab acabou (chegou em US$ 50,3 de 50) e a conta foi desativada, então fiz o trabalho numa conta AWS minha no plano gratuito, que usa créditos e não cobra no cartão. Como não tem Learner Lab, criei um usuário IAM `github-actions-nuvem` só com a policy `AmazonEC2ContainerRegistryPowerUser` e uma permissão para criar e remover regra de entrada em security group (que o pipeline usa para liberar o SSH temporário). Esse usuário não tem session token, então cadastrei 5 secrets em vez de 6 (não existe o `AWS_SESSION_TOKEN`).
- Usei a região us-east-2 (Ohio) e não a us-east-1, porque o plano gratuito da minha conta só libera essa região. A variable `AWS_REGION` ficou `us-east-2`.
- A AWS não aceita nome de security group começando com "sg-", então os nomes ficaram `nuvem-app-sg` e `nuvem-db-sg`.
- O repositório do professor não estava marcado como template, então não apareceu o botão "Use this template". Criei um repositório vazio e subi os mesmos arquivos, sem alterar nada.
- Na criação da EC2, a opção "My IP" pegou meu endereço IPv6, mas a instância só usa IPv4. Coloquei meu IPv4 /32 na mão nas regras 22 e 8000.

## Segurança

Security group da EC2 (`nuvem-app-sg`):

- entrada TCP 22: só o meu IP /32
- entrada TCP 8000: só o meu IP /32
- saída: padrão

Security group do banco (`nuvem-db-sg`):

- entrada PostgreSQL TCP 5432: só a partir do `nuvem-app-sg`
- o RDS está com Publicly accessible: No

O pipeline abre uma regra SSH /32 temporária para o IP do runner e remove no final. Depois dos deploys conferi o security group e só tinham as minhas duas regras, não sobrou nenhuma regra `github-actions-...`.

Também testei que o banco só responde de dentro da VPC: da EC2 a porta 5432 do endpoint conecta (IP privado 172.31.37.183) e do meu computador não conecta.

![EC2 em execução](evidencias/ec2.jpg)

![RDS Available](evidencias/rds-available.jpg)

![RDS sem acesso público](evidencias/rds-sem-acesso-publico.jpg)

![Security group da EC2](evidencias/sg-ec2.jpg)

![Security group do RDS](evidencias/sg-rds.jpg)

## Pipeline e ECR

Os quatro jobs ficaram verdes na main: Qualidade e testes, Build e teste com PostgreSQL, Publicar imagem no Amazon ECR e Deploy na EC2 e conexao com RDS. A imagem foi publicada no ECR com a tag do commit `163901919c8376354965332d31ce81b2f0c652ad`, que é a mesma imagem que está rodando na EC2.

O primeiro run falhou no job do ECR, no passo "Configurar credenciais AWS", e o deploy foi pulado. Isso aconteceu porque ele rodou sozinho no primeiro push, antes de eu cadastrar os secrets no ambiente `DES`, como o roteiro avisa.

![Quatro jobs verdes](evidencias/actions.jpg)

![Imagem no ECR](evidencias/ecr.jpg)

## Aplicação e /health

A aplicação abre no navegador com "Banco conectado" e o `/health` responde:

```
{"status":"ok","database":"connected"}
```

![Health no navegador](evidencias/health-navegador.png)

## Teste de persistência

1. Criei a tarefa "Teste de persistência - Roberta" pela interface. Na EC2 o container era o `2b9781f74f6e` ([evidencias/persistencia-antes.txt](evidencias/persistencia-antes.txt)).

![Tarefa antes do novo deploy](evidencias/app-antes.jpg)

2. Rodei o workflow de novo na main sem mudar nada no código. O deploy removeu o container antigo e criou outro.

3. Atualizei a página e a tarefa continuou lá. O container agora é o `77160e95558b` ([evidencias/persistencia-depois.txt](evidencias/persistencia-depois.txt)). Isso mostra que os dados ficam no RDS e não dentro do container.

![Tarefa depois do novo deploy](evidencias/app-depois.jpg)

4. Testei também com uma segunda tarefa fictícia: concluí, reabri e depois excluí.

![Tarefa concluída](evidencias/tarefa-concluida.jpg)

![Tarefa reaberta](evidencias/tarefa-reaberta.jpg)

![Tarefa excluída](evidencias/tarefa-excluida.jpg)

## Custos e encerramento

Usei só recursos pequenos (t3.micro, db.t4g.micro, 8 GiB na EC2 e 20 GiB no RDS) e criei um budget de US$ 5 com alerta por e-mail. Pelos preços de referência fica em torno de US$ 1 por dia com tudo ligado, e sai dos créditos do plano gratuito.

Depois da avaliação vou terminar a EC2, excluir o RDS sem snapshot final, apagar o repositório do ECR com as imagens, conferir se não sobrou volume ou snapshot, apagar os security groups, a chave de acesso e o usuário IAM, e remover os secrets do ambiente `DES`.
