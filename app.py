from collections import defaultdict

import streamlit as st

st.set_page_config(page_title="Acelera Almoço - Alocação de Mesas", layout="wide")


TABLE_CAPACITY = 4
TABLES = ["Mesa 1", "Mesa 2", "Mesa 3", "Mesa 4"]


def seed_people():
    """Base de exemplo para simular o fluxo da alocação."""
    return {
        "p1": {"nome": "João Silva", "empresa": "TechCorp", "tipo": "Aluno", "status": "Pago"},
        "p2": {"nome": "Maria Santos", "empresa": "TechCorp", "tipo": "Aluno", "status": "Pago"},
        "p3": {"nome": "Juliana Rodrigues", "empresa": "TechCorp", "tipo": "Aluno", "status": "Pago"},
        "p4": {"nome": "Pedro Costa", "empresa": "InnovaSoft", "tipo": "Aluno", "status": "Cortesia"},
        "p5": {"nome": "Roberto Lima", "empresa": "BigData Solutions", "tipo": "Aluno", "status": "Pago"},
        "p6": {"nome": "Alexandre Castro", "empresa": "BigData Solutions", "tipo": "Aluno", "status": "Pago"},
        "p7": {"nome": "Carlos Mendes", "empresa": "CloudTech", "tipo": "Aluno", "status": "Pago"},
        "p8": {"nome": "Fernanda Torres", "empresa": "AI Innovations", "tipo": "Aluno", "status": "Cortesia"},
        "p9": {"nome": "Marcos Pereira", "empresa": "CloudTech", "tipo": "Aluno", "status": "Pago"},
        "p10": {"nome": "Patricia Gomes", "empresa": "AI Innovations", "tipo": "Aluno", "status": "Cortesia"},
        "p11": {"nome": "Ricardo Souza", "empresa": "DataFlow", "tipo": "Aluno", "status": "Pago"},
        "p12": {"nome": "Ana Oliveira", "empresa": "DataFlow", "tipo": "Aluno", "status": "Pendente"},
        "p13": {"nome": "Lucia Fernandes", "empresa": "StartupX", "tipo": "Aluno", "status": "Pago"},
        "p14": {"nome": "Camila Alves", "empresa": "StartupX", "tipo": "Aluno", "status": "Pendente"},
        "e1": {"nome": "Entrevistador 1", "empresa": "Acelerador", "tipo": "Entrevistador", "status": "Cortesia"},
        "e2": {"nome": "Entrevistador 2", "empresa": "Acelerador", "tipo": "Entrevistador", "status": "Cortesia"},
        "e3": {"nome": "Entrevistador 3", "empresa": "Acelerador", "tipo": "Entrevistador", "status": "Cortesia"},
        "e4": {"nome": "Entrevistador 4", "empresa": "Acelerador", "tipo": "Entrevistador", "status": "Cortesia"},
    }


def init_state():
    if "people" not in st.session_state:
        st.session_state.people = seed_people()

    if "tables" not in st.session_state:
        st.session_state.tables = {
            "Mesa 1": ["p1", "p2", "p3", "e1"],
            "Mesa 2": ["p4", "p5", "p6", "e2"],
            "Mesa 3": ["p7", "p8", "p9", "p10"],
            "Mesa 4": ["p11"],
        }

    if "fila_espera" not in st.session_state:
        st.session_state.fila_espera = []

    if "show_suggestion" not in st.session_state:
        st.session_state.show_suggestion = False


def get_unallocated_ids():
    allocated = set(st.session_state.fila_espera)
    for members in st.session_state.tables.values():
        allocated.update(members)
    return [pid for pid in st.session_state.people if pid not in allocated]


def get_company_needs(person_ids):
    students_by_company = defaultdict(list)
    interviewers = []
    for pid in person_ids:
        person = st.session_state.people[pid]
        if person["tipo"] == "Aluno":
            students_by_company[person["empresa"]].append(pid)
        else:
            interviewers.append(pid)

    return students_by_company, interviewers


def suggest_allocation_2_1():
    unallocated = get_unallocated_ids()
    students_by_company, available_interviewers = get_company_needs(unallocated)

    if not students_by_company:
        st.info("Não há alunos sem mesa para sugerir alocação.")
        return

    free_by_table = {name: TABLE_CAPACITY - len(members) for name, members in st.session_state.tables.items()}
    allocations = []
    not_allocated = []

    # Ordena por grupos maiores para aumentar chance de encaixe
    ordered_companies = sorted(students_by_company.items(), key=lambda item: len(item[1]), reverse=True)

    for company, student_ids in ordered_companies:
        required_seats = len(student_ids) + 1  # regra 2:1 -> cada empresa precisa de 1 entrevistador
        candidate_tables = [
            table for table, free in free_by_table.items() if free >= required_seats
        ]

        if not candidate_tables:
            not_allocated.extend(student_ids)
            continue

        if not available_interviewers:
            not_allocated.extend(student_ids)
            continue

        # Menor mesa que comporta o grupo para reduzir fragmentação
        chosen_table = min(candidate_tables, key=lambda table: free_by_table[table])
        interviewer_id = available_interviewers.pop(0)

        allocations.append((chosen_table, student_ids + [interviewer_id]))
        free_by_table[chosen_table] -= required_seats

    for table, members in allocations:
        st.session_state.tables[table].extend(members)

    if allocations:
        st.success(f"Sugestão aplicada: {len(allocations)} empresa(s) alocada(s) com regra 2:1.")

    if not_allocated:
        names = ", ".join(st.session_state.people[pid]["nome"] for pid in not_allocated)
        st.warning(
            "Não foi possível alocar todos os grupos sem mesa. "
            f"Mantidos sem alocação: {names}."
        )


def move_person(person_id, source, destination):
    if destination == source:
        return

    if destination.startswith("Mesa") and len(st.session_state.tables[destination]) >= TABLE_CAPACITY:
        st.error(f"{destination} está lotada.")
        return

    if source == "fila":
        st.session_state.fila_espera.remove(person_id)
    else:
        st.session_state.tables[source].remove(person_id)

    if destination == "fila":
        st.session_state.fila_espera.append(person_id)
    elif destination.startswith("Mesa"):
        st.session_state.tables[destination].append(person_id)


def render_person(person_id, source):
    person = st.session_state.people[person_id]
    pill = "👤" if person["tipo"] == "Aluno" else "🎤"
    st.write(f"{pill} **{person['nome']}** · {person['empresa']} · {person['tipo']} · *{person['status']}*")

    cols = st.columns([2, 1, 1])
    with cols[0]:
        destino = st.selectbox(
            f"Destino {person_id}",
            ["Sem alteração", *TABLES, "fila"],
            key=f"dest_{source}_{person_id}",
            label_visibility="collapsed",
        )
    with cols[1]:
        if st.button("Mover", key=f"move_{source}_{person_id}") and destino != "Sem alteração":
            move_person(person_id, source, destino)
            st.rerun()
    with cols[2]:
        if source != "fila" and st.button("Remover p/ fila", key=f"queue_{source}_{person_id}"):
            move_person(person_id, source, "fila")
            st.rerun()


init_state()

st.title("Alocação de Mesas")
st.caption("Visualize, sugira e ajuste a disposição dos participantes.")

# Card superior com total sem mesa
unallocated_ids = get_unallocated_ids()
unallocated_count = len(unallocated_ids)

card_col, spacer = st.columns([2, 5])
with card_col:
    st.metric(
        label="Pessoas sem mesa atribuída",
        value=unallocated_count,
        help="Soma total de pessoas que ainda não estão em mesa nem na fila lateral.",
    )
    if st.button("Abrir opções de alocação", use_container_width=True):
        st.session_state.show_suggestion = not st.session_state.show_suggestion

if st.session_state.show_suggestion:
    st.info(
        "Opção 2:1 ativa: o sistema sugere mesa para manter pessoas da mesma empresa juntas "
        "e adiciona 1 entrevistador por empresa alocada."
    )
    if st.button("Alocar automaticamente (2:1)", type="primary"):
        suggest_allocation_2_1()
        st.rerun()

# Filtros
st.subheader("Filtros")
fc1, fc2, fc3 = st.columns(3)
with fc1:
    search = st.text_input("Buscar participante")
with fc2:
    company_filter = st.selectbox(
        "Empresa",
        ["Todas"] + sorted({p["empresa"] for p in st.session_state.people.values()}),
    )
with fc3:
    status_filter = st.selectbox(
        "Status",
        ["Todos"] + sorted({p["status"] for p in st.session_state.people.values()}),
    )


def filter_person(person):
    if search and search.lower() not in person["nome"].lower():
        return False
    if company_filter != "Todas" and person["empresa"] != company_filter:
        return False
    if status_filter != "Todos" and person["status"] != status_filter:
        return False
    return True


main_col, queue_col = st.columns([4, 1.3])

with main_col:
    st.subheader("Mesas")
    table_cols = st.columns(2)
    for idx, table in enumerate(TABLES):
        with table_cols[idx % 2]:
            with st.container(border=True):
                used = len(st.session_state.tables[table])
                st.markdown(f"### {table} · {used}/{TABLE_CAPACITY}")

                members = st.session_state.tables[table]
                visible = [pid for pid in members if filter_person(st.session_state.people[pid])]

                if not visible:
                    st.caption("Nenhum participante com os filtros atuais.")
                else:
                    for pid in visible:
                        render_person(pid, table)
                        st.divider()

    st.subheader("Sem mesa atribuída")
    if unallocated_ids:
        for pid in unallocated_ids:
            person = st.session_state.people[pid]
            if filter_person(person):
                st.write(f"• **{person['nome']}** · {person['empresa']} · {person['tipo']} · *{person['status']}*")
    else:
        st.success("No momento, todas as pessoas estão em mesa ou na fila lateral.")

with queue_col:
    st.subheader("Fila lateral")
    st.caption(
        "Use esta fila para segurar participantes removidos das mesas em casos de superlotação."
    )

    if not st.session_state.fila_espera:
        st.info("Fila vazia")
    else:
        for pid in list(st.session_state.fila_espera):
            person = st.session_state.people[pid]
            if not filter_person(person):
                continue
            with st.container(border=True):
                st.write(f"**{person['nome']}**")
                st.caption(f"{person['empresa']} · {person['tipo']}")
                dest = st.selectbox(
                    f"Enviar para mesa ({pid})",
                    ["Selecionar mesa", *TABLES],
                    key=f"fila_dest_{pid}",
                    label_visibility="collapsed",
                )
                if st.button("Alocar", key=f"fila_move_{pid}") and dest != "Selecionar mesa":
                    move_person(pid, "fila", dest)
                    st.rerun()
