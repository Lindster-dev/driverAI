# DriverAI - Plataforma de Conexão Instrutor-Aluno

Aplicativo Django para conexão entre instrutores de direção e alunos, com suporte a geolocalização (PostGIS), agendamento de aulas, avaliações e transações.

---

## Índice

1. [O que foi feito](#o-que-foi-feito)
2. [O que está pronto](#o-que-está-pronto)
3. [Modelos e Classes](#modelos-e-classes)
4. [API de busca por proximidade](#api-de-busca-por-proximidade)
5. [Arquitetura e Decisões Técnicas](#arquitetura-e-decisões-técnicas)
6. [Estrutura do Projeto](#estrutura-do-projeto)
7. [Tabelas do Banco](#tabelas-do-banco)
8. [Como Executar](#como-executar)

---

## O que foi feito

Cronologia do que foi implementado neste projeto:

| Etapa | O que foi feito |
|-------|-----------------|
| **1** | **Projeto Django** – Criado com `django-admin startproject config` e app `core` com `startapp core`. |
| **2** | **Modelos** – Definidos em `core/models.py`: `User`, `InstructorProfile`, `InstructorAvailability`, `Lesson`, `Review`, `Transaction`, mais 5 classes de Choices. |
| **3** | **Configuração** – `config/settings.py` ajustado para PostGIS, `AUTH_USER_MODEL`, `core` em `INSTALLED_APPS`, `MEDIA_URL`/`MEDIA_ROOT` para avatares. |
| **4** | **Admin** – `core/admin.py` com `UserAdmin` customizado e registro dos outros modelos. |
| **5** | **URLs** – `config/urls.py` configurado para servir arquivos de mídia em modo DEBUG. |
| **6** | **Banco de dados** – `scripts/create_tables.sql` criado para criar as tabelas diretamente no PostgreSQL/PostGIS. |
| **7** | **Tabelas** – Executado o script SQL contra o banco Docker; as 6 tabelas foram criadas com sucesso. |
| **8** | **Dependências** – `requirements.txt` com Django, psycopg2-binary e Pillow. |
| **9** | **API REST (Geo)** – Implementada busca de instrutores por proximidade: `core/serializers.py` (UserSerializer + InstructorProfileSerializer GeoJSON), `core/views.py` (InstructorDistanceAPIView), `core/urls.py` (rota `api/v1/instructors/search/`). |
| **10** | **DRF e GIS** – Adicionados `djangorestframework` e `djangorestframework-gis` em `INSTALLED_APPS` e em `requirements.txt`. |

---

## O que está pronto

| Item | Status | Observação |
|------|--------|------------|
| Modelos Django | pronto | 6 modelos + 5 Choices |
| Admin Django | pronto | Todos os modelos registrados |
| Banco PostgreSQL + PostGIS | pronto | Via Docker |
| Tabelas no banco | pronto | Criadas via script SQL |
| Migrações Django | pendente | Requer GDAL instalado |
| API REST (busca por proximidade) | pronto | GeoJSON em `/api/v1/instructors/search/` |
| Autenticação JWT/OAuth | não feito | Será implementada depois |
| Frontend | não feito | Será implementado depois |

---

## Modelos e Classes

O arquivo `core/models.py` contém toda a camada de dados da aplicação. As classes estão organizadas em **Choices** (enums) e **Modelos** (entidades).

---

### Choices (Enums)

Classes que definem valores fixos para os campos. Evitam strings soltas e centralizam possíveis mudanças.

#### `UserType` (TextChoices)

```python
class UserType(models.TextChoices):
    STUDENT = "STUDENT", "Aluno"
    INSTRUCTOR = "INSTRUCTOR", "Instrutor"
```

- **Uso**: Campo `user_type` em `User`.
- **Valores**: `STUDENT` ou `INSTRUCTOR`.

---

#### `CNHCategory` (TextChoices)

```python
class CNHCategory(models.TextChoices):
    A = "A", "Categoria A"
    B = "B", "Categoria B"
    AB = "AB", "Categoria AB"
```

- **Uso**: Campo `cnh_category` em `InstructorProfile`.
- **Valores**: `A`, `B`, `AB`.

---

#### `DayOfWeek` (IntegerChoices)

```python
class DayOfWeek(models.IntegerChoices):
    MONDAY = 0, "Segunda-feira"
    TUESDAY = 1, "Terça-feira"
    # ... até SUNDAY = 6
```

- **Uso**: Campo `day_of_week` em `InstructorAvailability`.
- **Valores**: 0 (segunda) a 6 (domingo).

---

#### `LessonStatus` (TextChoices)

```python
class LessonStatus(models.TextChoices):
    PENDING = "PENDING", "Pendente"
    CONFIRMED = "CONFIRMED", "Confirmada"
    COMPLETED = "COMPLETED", "Concluída"
    CANCELLED = "CANCELLED", "Cancelada"
```

- **Uso**: Campo `status` em `Lesson`.
- **Default**: `PENDING`.

---

#### `TransactionStatus` (TextChoices)

```python
class TransactionStatus(models.TextChoices):
    PAID = "PAID", "Paga"
    REFUNDED = "REFUNDED", "Reembolsada"
    FAILED = "FAILED", "Falhou"
```

- **Uso**: Campo `status` em `Transaction`.

---

### Modelos (Entidades)

#### `User` – Usuário customizado

Estende `AbstractUser` do Django. Representa alunos e instrutores.

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | UUIDField (PK) | Chave primária UUID, não editável |
| `username` | — | Desabilitado (`None`) |
| `email` | EmailField | Login principal, único |
| `user_type` | CharField | `STUDENT` ou `INSTRUCTOR` |
| `phone` | CharField | Telefone (opcional) |
| `avatar` | ImageField | Foto em `avatars/ano/mes/` |

**Herda de AbstractUser**: `password`, `first_name`, `last_name`, `is_active`, `is_staff`, etc.

**Configurações**:
- `USERNAME_FIELD = "email"`
- `REQUIRED_FIELDS = ["first_name", "last_name", "user_type"]`
- `db_table = "core_user"`

**Por que UUID**: IDs imprevisíveis e mais seguros para APIs públicas.

---

#### `InstructorProfile` – Perfil do instrutor

Relacionamento **1:1** com `User`. Apenas usuários com `user_type=INSTRUCTOR` devem ter perfil.

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | UUIDField (PK) | Chave primária |
| `user` | OneToOneField(User) | Referência ao usuário instrutor |
| `bio` | TextField | Biografia |
| `cnh_category` | CharField | `A`, `B` ou `AB` |
| `hourly_rate` | DecimalField | Preço por hora (R$) |
| `is_verified` | BooleanField | Verificação do instrutor |
| `location` | PointField(geography=True) | Coordenadas PostGIS |
| `rating_avg` | FloatField | Média das avaliações (0–5) |

**Validações**: `rating_avg` entre 0 e 5.

**Índice**: `location` (GIST) para consultas espaciais.

**PointField**: `geography=True` usa coordenadas em metros (SRID 4326 – WGS84).

---

#### `InstructorAvailability` – Disponibilidade do instrutor

Relacionamento **N:1** com `InstructorProfile`. Define horários por dia da semana.

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | UUIDField (PK) | Chave primária |
| `instructor` | ForeignKey(InstructorProfile) | Instrutor |
| `day_of_week` | PositiveSmallIntegerField | 0–6 (segunda–domingo) |
| `start_time` | TimeField | Início |
| `end_time` | TimeField | Fim |

**Constraint**: `unique_instructor_day` – um instrutor só pode ter um intervalo por dia.

**Exemplo**: Segunda 08:00–12:00.

---

#### `Lesson` – Aula agendada

Relaciona um **aluno** (`User`) e um **instrutor** (`InstructorProfile`).

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | UUIDField (PK) | Chave primária |
| `student` | ForeignKey(User) | Aluno |
| `instructor` | ForeignKey(InstructorProfile) | Instrutor |
| `scheduled_at` | DateTimeField | Data e hora |
| `status` | CharField | PENDING, CONFIRMED, COMPLETED, CANCELLED |
| `price_at_booking` | DecimalField | Preço no momento da reserva |
| `pickup_address` | CharField | Endereço de embarque |

**Índices**: `status`, `scheduled_at`.

**Relacionamentos**:
- `related_name="lessons_as_student"` em Student (evita conflito com `lessons` do instrutor)
- `related_name="lessons"` em Instructor

---

#### `Review` – Avaliação da aula

Relacionamento **1:1** com `Lesson`. Uma aula pode ter no máximo uma avaliação.

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | UUIDField (PK) | Chave primária |
| `lesson` | OneToOneField(Lesson) | Aula avaliada |
| `rating` | PositiveSmallIntegerField | Nota 1–5 |
| `comment` | TextField | Comentário opcional |

**Validações**: `rating` entre 1 e 5.

---

#### `Transaction` – Transação financeira

Relacionamento **N:1** com `Lesson`. Uma aula pode ter várias transações (ex.: pagamento e reembolso).

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | UUIDField (PK) | Chave primária |
| `lesson` | ForeignKey(Lesson) | Aula |
| `gateway_id` | CharField | ID do gateway |
| `amount` | DecimalField | Valor (R$) |
| `status` | CharField | PAID, REFUNDED, FAILED |

**Índice**: `status`.

---

### Diagrama de relacionamentos

```
User (core_user)
  │
  ├── 1:1 ──► InstructorProfile (core_instructor_profile)
  │              │
  │              ├── 1:N ──► InstructorAvailability (core_instructor_availability)
  │              │
  │              └── 1:N ──► Lesson (core_lesson)
  │                            │
  │                            ├── 1:1 ──► Review (core_review)
  │                            │
  │                            └── 1:N ──► Transaction (core_transaction)
  │
  └── 1:N ──► Lesson (core_lesson) [como student]
```

---

## API de busca por proximidade

API para o app Flutter consumir instrutores por geolocalização. Usa **Django Rest Framework** e **djangorestframework-gis** para retornar **GeoJSON**.

---

### O que foi implementado

| Arquivo | O que faz |
|--------|-----------|
| `core/serializers.py` | Serializers para a API: `UserSerializer` (nome + avatar) e `InstructorProfileSerializer` (GeoJSON). |
| `core/views.py` | `InstructorDistanceAPIView`: recebe `lat`, `lon`, `radius` (e opcionalmente `cnh_category`), filtra por distância e retorna lista. |
| `core/urls.py` | Rota `api/v1/instructors/search/` apontando para a view. |
| `config/settings.py` | `rest_framework` e `rest_framework_gis` em `INSTALLED_APPS`. |
| `requirements.txt` | `djangorestframework` e `djangorestframework-gis`. |

---

### Por que usei cada coisa

#### Dependências: DRF e djangorestframework-gis

- **djangorestframework**: padrão para APIs REST em Django (serializers, views genéricas, respostas JSON, tratamento de erros).
- **djangorestframework-gis**: adiciona suporte a geometrias no DRF; fornece `GeoFeatureModelSerializer`, que monta automaticamente o formato **GeoJSON** (FeatureCollection com `type`, `features`, `geometry` e `properties`), que o Flutter e mapas consomem bem.

#### Serializers (`core/serializers.py`)

- **UserSerializer**: expõe só o que o app precisa do usuário (id, nome, avatar). **Por que aninhado**: o instrutor é um perfil ligado a um User; o cliente precisa do nome e da foto sem fazer outra requisição.
- **full_name** e **avatar_url** como `SerializerMethodField`: `get_full_name()` usa `get_full_name()` do User ou o email; `get_avatar_url()` monta a **URL absoluta** do avatar com `request.build_absolute_uri()`, para o Flutter poder carregar a imagem sem saber o host.
- **InstructorProfileSerializer** com **GeoFeatureModelSerializer**: o campo `location` (Point) vira a geometria do GeoJSON; os outros campos vão em `properties`. Assim o retorno é um FeatureCollection padrão.
- **geo_field = "location"**: indica qual campo do modelo é a geometria (Point no PostGIS).
- **distance_km** como `SerializerMethodField`: a distância é calculada na view com `annotate(distance=Distance(...))`; no serializer só convertemos para km e arredondamos, porque o objeto `Distance` do Django não seria serializado de forma amigável.

#### View (`core/views.py`)

- **ListAPIView**: view genérica do DRF para listagem (GET) com paginação e serialização; evita repetir código de resposta.
- **Query params `lat`, `lon`, `radius`**: padrão para buscas por proximidade; o Flutter envia a posição do usuário e o raio em km.
- **location__distance_lte**: lookup do GeoDjango que usa PostGIS para filtrar “pontos a até X metros/km do ponto dado”. O filtro roda no banco, usando índice espacial (GIST), então é eficiente.
- **D(km=radius_f)**: `D` é a classe de distância do Django (metros, km, etc.); em km o cliente entende direto e o PostGIS trata corretamente com geography.
- **annotate(distance=Distance("location", point))**: calcula a distância real de cada instrutor ao ponto de busca e anexa ao objeto; o serializer usa isso para `distance_km`. Assim o app pode ordenar ou exibir “a X km”.
- **order_by("distance")**: resultados ordenados do mais próximo ao mais longe.
- **is_verified=True** e **location__isnull=False**: só instrutores verificados e com localização cadastrada aparecem na busca.
- **Filtro opcional cnh_category**: o cliente pode restringir por categoria (A, B, AB); validamos com `CNHCategory.choices` para não aceitar valor inválido.
- **select_related("user")**: evita N+1 queries ao acessar `profile.user` em cada resultado.
- **try/except** em `get_queryset` e **validação em `list()`**: coordenadas inválidas (não numéricas, fora dos ranges) ou Point que falha geram queryset vazio ou resposta 400 com mensagem clara, em vez de 500. Lat (-90 a 90), lon (-180 a 180), radius (0 a 500 km) limitam abusos e erros.

#### URLs (`core/urls.py`)

- **api/v1/instructors/search/**: prefixo `api/v1/` deixa espaço para outras versões da API; `instructors/search/` deixa claro que é busca de instrutores. Rota registrada no `config/urls.py` com `include("core.urls")`.

---

### Endpoint e exemplo de resposta

**GET** `/api/v1/instructors/search/?lat=-23.5505&lon=-46.6333&radius=10`

Parâmetros opcionais: `cnh_category=A` (ou B, AB).

**Resposta (GeoJSON):**

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Point",
        "coordinates": [-46.6333, -23.5505]
      },
      "properties": {
        "id": "uuid-do-perfil",
        "user": {
          "id": "uuid-do-user",
          "full_name": "João Silva",
          "avatar_url": "http://localhost:8000/media/avatars/2025/02/foto.jpg"
        },
        "bio": "Instrutor há 10 anos...",
        "cnh_category": "B",
        "hourly_rate": "150.00",
        "is_verified": true,
        "rating_avg": 4.5,
        "distance_km": 2.34
      }
    }
  ]
}
```

**Erros (400):** parâmetros faltando, lat/lon/radius inválidos ou fora do range, coordenadas que não formam ponto válido — a resposta traz um objeto `error` com a mensagem.

---

### Comandos para instalar dependências da API

```bash
pip install djangorestframework djangorestframework-gis
```

Ou, com o projeto:

```bash
pip install -r requirements.txt
```

---

## Arquitetura e Decisões Técnicas

### Por que Django + PostGIS?

- **Django**: ORM, admin, autenticação prontos.
- **PostGIS**: busca por proximidade (ex.: instrutores a 5 km).

### Por que UUID como chave primária?

- **Segurança**: IDs não sequenciais.
- **Escalabilidade**: Sem colisão em múltiplos bancos.
- **API**: URLs mais seguras.

### Por que CustomUser com email como username?

- **Simplicidade**: Um único identificador de login.
- **UX**: Sem necessidade de criar username.

### Por que prefixo `core_` nas tabelas?

- **Organização**: Tabelas do app `core` identificadas.
- **Evitar conflitos**: Com outros apps.
- **Legibilidade**: Em SQL e backups.

### Índices (status, scheduled_at, location)

- **status**: Filtros frequentes em aulas e transações.
- **scheduled_at**: Listagens e relatórios por data.
- **location**: Consultas espaciais no PostGIS.

---

## Estrutura do Projeto

```
project_driverAI/
├── config/                   # Configurações Django
│   ├── settings.py           # PostGIS, AUTH_USER_MODEL, MEDIA
│   ├── urls.py               # Rotas + servir mídia em DEBUG
│   ├── asgi.py
│   └── wsgi.py
├── core/                     # App principal
│   ├── models.py             # 6 modelos + 5 Choices
│   ├── serializers.py        # DRF: UserSerializer, InstructorProfileSerializer (GeoJSON)
│   ├── views.py              # InstructorDistanceAPIView (busca por proximidade)
│   ├── urls.py               # api/v1/instructors/search/
│   ├── admin.py              # Registro no admin
│   ├── apps.py
│   └── migrations/
├── scripts/
│   └── create_tables.sql     # Criação das tabelas via SQL
├── media/                    # Avatares (criado em runtime)
├── docker-compose.yml        # PostgreSQL + PostGIS + pgAdmin
├── manage.py
├── requirements.txt
└── README.md
```

---

## Tabelas do Banco

| Tabela | Descrição |
|--------|-----------|
| `core_user` | Usuários (alunos e instrutores) |
| `core_instructor_profile` | Perfil do instrutor |
| `core_instructor_availability` | Disponibilidade por dia |
| `core_lesson` | Aulas agendadas |
| `core_review` | Avaliações |
| `core_transaction` | Transações financeiras |

### Colunas principais

**core_user**: id, email, user_type, phone, avatar, password, first_name, last_name, etc.

**core_instructor_profile**: id, user_id, bio, cnh_category, hourly_rate, is_verified, location (geography), rating_avg

**core_instructor_availability**: id, instructor_id, day_of_week, start_time, end_time

**core_lesson**: id, student_id, instructor_id, scheduled_at, status, price_at_booking, pickup_address

**core_review**: id, lesson_id, rating, comment

**core_transaction**: id, lesson_id, gateway_id, amount, status

---

## Como Executar

### Pré-requisitos

1. **Docker** (PostgreSQL + PostGIS)
2. **GDAL** (opcional para migrações Django)
   - macOS: `brew install gdal`
   - Ubuntu: `sudo apt-get install gdal-bin libgdal-dev`

### Passos

**Opção A – Via Django (requer GDAL)**

```bash
docker compose up -d
source venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations core
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

**Opção B – Via SQL (sem GDAL)**

```bash
docker compose up -d
docker exec -i instrutor_db psql -U lindster -d instrutor_app < scripts/create_tables.sql
```

### Credenciais

| Serviço | Valor |
|---------|-------|
| Banco | instrutor_app |
| Usuário | lindster |
| Senha | project_driverai |
| Porta | 5432 |
| pgAdmin | http://localhost:8080 (admin@admin.com / admin) |

**Admin Django**: http://127.0.0.1:8000/admin/

**API busca instrutores (GeoJSON)**: http://127.0.0.1:8000/api/v1/instructors/search/?lat=-23.5505&lon=-46.6333&radius=10

---

## Resumo

| Decisão | Motivo |
|---------|--------|
| UUID como PK | Segurança e escalabilidade |
| Email como username | Login simplificado |
| PostGIS | Geolocalização e busca por proximidade |
| Prefixo `core_` | Organização e clareza |
| Índices em status/datas/location | Performance |
| Choices para enums | Consistência e manutenção |
| DRF + djangorestframework-gis | API REST + GeoJSON para o Flutter |
| GeoFeatureModelSerializer | Formato padrão GeoJSON (FeatureCollection) |
| location__distance_lte + Distance | Filtro e ordenação por proximidade no PostGIS |
| Validação de lat/lon/radius na view | Respostas 400 em vez de 500 para dados inválidos |
