# Projeto final de Computação em Nuvem — EC2 + RDS

Aplicação de lista de tarefas em FastAPI, com interface web e dados persistidos no PostgreSQL. O objetivo é implantar e validar a infraestrutura na AWS, **sem escrever código ou editar o workflow**. O ECR armazena a imagem Docker testada. O Amazon RDS é o único banco de produção; o PostgreSQL do Compose serve apenas à CI e ao teste local.

## 1. Arquitetura

```text
GitHub (main) -> Actions (testes -> build + PostgreSQL de CI -> ECR -> SSH)
                                                ECR -> EC2 (Docker :8000)
                                                          |
                                                  TLS :5432 -> RDS PostgreSQL privado
```

O pipeline cria uma regra SSH temporária /32 no Security Group da EC2 para o runner e tenta removê-la ao final. O RDS aceita somente o grupo de segurança da EC2. A aplicação não possui autenticação: mantenha a porta 8000 restrita aos IPs de alunos/professor e use dados fictícios.

## 2. O que já está pronto

- `app/main.py`, `app/db.py`, `app/static/index.html`: API CRUD, interface, acesso PostgreSQL, criação automática da tabela `tasks`, `/health` consulta o banco.
- `Dockerfile`: imagem Linux amd64, usuário não root, certificado CA do RDS.
- `compose.yaml`: ambiente de teste com PostgreSQL 16; não é usado no deploy AWS.
- `tests/test_api.py`: testes unitários com mocks.
- `scripts/smoke_test.py`: teste CRUD e persistência com PostgreSQL real em CI.
- `scripts/deploy.sh`: deploy por SSH e health check.
- `.github/workflows/ci.yml`: pipeline completo. Nenhum dado de conta está fixo no código.

## 3. Passos resumidos

1. No GitHub, escolha **Use this template > Create a new repository**. Crie o ambiente `DES` em Settings > Environments. Verifique Actions habilitado. O primeiro push pode falhar até configurar o ambiente.
2. Inicie o AWS Academy Learner Lab. Use uma única região (ex.: `us-east-1`) e a mesma VPC em todos os recursos. Confira orçamento e permissões.
3. Crie o ECR privado `projeto-final-nuvem` (nome do repositório, sem URI); escolha tags Mutable para permitir reexecuções do mesmo commit.
4. Crie a EC2 Ubuntu Server LTS x86_64, t3.micro ou menor classe permitida, disco gp3 ~8–12 GiB, subnet pública com IPv4 público, SG `sg-nuvem-app`. Crie e baixe a chave de acesso EC2 `.pem`. No SG permita TCP 22 e TCP 8000 apenas a partir do seu IP (e IP do professor em 8000 quando necessário). Saída padrão para internet e RDS. Não abra 5432 na EC2. Não use `0.0.0.0/0` para SSH ou aplicação.
5. Crie SG `sg-nuvem-db` na mesma VPC com entrada PostgreSQL TCP 5432 **somente a partir do SG da EC2**. Crie RDS PostgreSQL 16, Standard create, Single-AZ, classe micro permitida, armazenamento mínimo permitido, senha auto-gerenciada pelo aluno (Self managed), usuário `postgres`, banco inicial `tarefas`, autenticação por senha, sem acesso público, mesma VPC, DB subnet group com sub-redes em pelo menos duas AZs; selecione `sg-nuvem-db` e não associe SG público. Se preferir a conexão automática EC2 do RDS, confira os SGs criados; não duplique regras. Aguarde Available. Copie endpoint (sem https/porta) e confirme 5432. Use o usuário master apenas neste laboratório; em produção crie usuário de aplicação com privilégios mínimos.
6. Acesse o Ubuntu pela chave `.pem`. Antes de aceitar o host pela primeira vez, compare a impressão digital com EC2 > Actions > Monitor and troubleshoot > Get system log.

```bash
sudo apt update
sudo apt install -y docker.io curl
sudo systemctl enable --now docker
sudo usermod -aG docker ubuntu
newgrp docker
docker ps
```

7. Crie um par de chaves exclusivo do Actions em seu computador. No PowerShell:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.ssh"
ssh-keygen -t ed25519 -C "github-actions-nuvem" -f "$env:USERPROFILE\.ssh\nuvem-actions"
Get-Content "$env:USERPROFILE\.ssh\nuvem-actions.pub"
```

Pressione Enter duas vezes para passphrase vazia. Na EC2, execute `mkdir -p ~/.ssh; chmod 700 ~/.ssh; nano ~/.ssh/authorized_keys`; cole a chave pública em nova linha e preserve chaves existentes; salve e `chmod 600 ~/.ssh/authorized_keys`. Teste localmente com `ssh -i "$env:USERPROFILE\.ssh\nuvem-actions" -o IdentitiesOnly=yes ubuntu@SEU_IP_PUBLICO`. Copie a privada completa com `Get-Content -Raw "$env:USERPROFILE\.ssh\nuvem-actions" | Set-Clipboard` e cole somente no secret. Se gerar na EC2 em uma sessão confiável, use `ssh-keygen -t ed25519 -f ~/.ssh/nuvem-actions -N "" -C github-actions-nuvem`, `cat ~/.ssh/nuvem-actions.pub >> ~/.ssh/authorized_keys`, `chmod 600 ~/.ssh/authorized_keys`; transfira a privada por canal seguro ao GitHub e remova a cópia da EC2 após confirmar o deploy. Não sobrescreva chaves existentes.
8. Na sessão EC2 confiável, substitua SEU_IP_PUBLICO pelo endereço IPv4 público atual e obtenha a linha inteira do known_hosts:

```bash
sudo awk -v host="SEU_IP_PUBLICO" '{print host, $1, $2}' /etc/ssh/ssh_host_ed25519_key.pub
```

9. Configure os dados abaixo exclusivamente no ambiente `DES` (Settings > Environments > DES). Use os dados reais da sua conta e instância, não os exemplos.

### Environment secrets (6)

| Nome | Origem |
|---|---|
| `AWS_ACCESS_KEY_ID` | AWS Academy > AWS Details > AWS CLI > Show |
| `AWS_SECRET_ACCESS_KEY` | Mesma sessão AWS CLI |
| `AWS_SESSION_TOKEN` | Mesma sessão AWS CLI (renove os três em conjunto) |
| `EC2_SSH_PRIVATE_KEY` | Conteúdo completo da chave privada dedicada ao Actions (sem .pub) |
| `EC2_SSH_KNOWN_HOSTS` | Linha `IP ssh-ed25519 ...` obtida da EC2 |
| `DB_PASSWORD` | Senha definida ao criar RDS (não a senha AWS) |

### Environment variables (8)

| Nome | Valor / local |
|---|---|
| `AWS_REGION` | `us-east-1` (região, não AZ `us-east-1a`) |
| `ECR_REPOSITORY` | `projeto-final-nuvem` |
| `EC2_HOST` | EC2 > Instances > Public IPv4 address |
| `EC2_USER` | `ubuntu` |
| `EC2_SG_ID` | EC2 > Security Groups > Group ID do SG da aplicação (`sg-...`) |
| `DB_HOST` | RDS > Databases > Connectivity & security > Endpoint |
| `DB_NAME` | `tarefas` (Initial database name) |
| `DB_USER` | `postgres` (Master username configurado) |

`SSH_AUTO_OPEN` é opcional; por padrão `true`. Se o Lab negar `ec2:AuthorizeSecurityGroupIngress` ou `ec2:RevokeSecurityGroupIngress`, solicite solução ao professor. Somente com runner/rede autorizados com IP estável e regra SSH restrita, configure `SSH_AUTO_OPEN=false`. Não exponha a porta 22 à internet inteira. A CI não precisa de credenciais AWS em pull requests.

10. GitHub > Actions > CI/CD - EC2 e RDS > Run workflow > main. Aguarde os quatro jobs verdes. Se a execução falhar, veja o primeiro erro e corrija a configuração. Se o artefato de imagem (1 dia) tiver expirado, execute o workflow completo de novo.
11. Abra `http://SEU_IP_PUBLICO:8000/` e `http://SEU_IP_PUBLICO:8000/health`. Resultado esperado: `{"status":"ok","database":"connected"}`. Crie uma tarefa identificável e rode novamente o workflow em main. A tarefa deve permanecer após recriar o container. Valide ainda concluir, reabrir e excluir outra tarefa de teste. Para evidência, compare o ID do container antes/depois com `docker ps`.
12. Entregue o link do repositório, execução verde, evidência da EC2/RDS (RDS privado e SG 5432 com origem EC2), tela da aplicação com tarefa persistente antes/depois e health check; não mostre chaves/senhas. Após a avaliação, encerre recursos e confira custos.

## 4. Teste local (opcional)

Com Docker e Compose instalados:

```bash
docker compose up --build -d
# http://localhost:8000
python scripts/smoke_test.py
docker compose down
# docker compose down -v apaga SOMENTE os dados de teste locais
```

O Compose usa credenciais fictícias e não expõe o banco à internet. Na AWS o deploy não usa Compose: a imagem recebe variáveis via SSH e o banco fica no RDS. O deploy usa TLS `verify-full` para o PostgreSQL. Não use o banco local como substituto do RDS.

## 5. Troubleshooting

| Erro | O que conferir |
|---|---|
| `security token ... expired` | Renove os 3 secrets AWS da mesma sessão. |
| `AccessDenied` em regra SSH | Lab pode restringir IAM; fale com professor. Não abra SSH para todos. |
| `Host key verification failed` | IP atual e known_hosts correto; gere a linha a partir de sessão confiável. |
| `error in libcrypto` | Chave privada completa, cabeçalho e rodapé, sem .pub; script remove CR. |
| `Permission denied (publickey)` | Chave pública no authorized_keys do ubuntu; teste local. |
| `docker.sock permission denied` | Grupo docker: `sudo usermod -aG docker ubuntu`, nova sessão SSH. |
| `database ... unavailable` / health 503 | RDS Available, endpoint sem URL, VPC igual, SG 5432 origem EC2, nome/usuário/senha, TLS. |
| `database "tarefas" does not exist` | Initial database name deve ser tarefas. Em caso de recurso já criado, crie o banco com cliente PostgreSQL autorizado ou recrie RDS vazio conforme professor. |
| `Connection timed out` no navegador | IPv4 público atual, SG 8000 permitido para seu IP, `docker ps`. |

Em caso de execução cancelada ou credenciais expiradas, confira o SG da EC2 e remova qualquer regra temporária `github-actions-...` restante. Não rode `docker inspect` em captura de tela: as variáveis do container incluem a senha do banco. O fluxo é didático, sem rollback automático, sem HTTPS no navegador e sem autenticação da aplicação; não use para produção.

## 6. Limpeza

Depois de entregar e receber autorização do professor: EC2 > Terminate; RDS > Delete (desabilite proteção se necessário, descarte snapshot final apenas para dados descartáveis); ECR > Delete repository (incluindo imagens); remova SGs próprios após dependências, volumes/snapshots desnecessários e IP elástico se criado. Apague secrets do ambiente, revogue chaves não usadas. Encerrar sessão do Lab não é garantia de excluir recursos; confira orçamento.

Documentação oficial: [RDS + EC2](https://docs.aws.amazon.com/pt_br/AmazonRDS/latest/UserGuide/CHAP_GettingStarted.CreatingConnecting.PostgreSQL.html), [SSL PostgreSQL](https://docs.aws.amazon.com/pt_br/AmazonRDS/latest/UserGuide/PostgreSQL.Concepts.General.SSL.html), [ECR](https://docs.aws.amazon.com/AmazonECR/latest/userguide/registry_auth.html), [GitHub Actions](https://docs.github.com/en/actions), [Security Groups](https://docs.aws.amazon.com/cli/latest/reference/ec2/authorize-security-group-ingress.html).
