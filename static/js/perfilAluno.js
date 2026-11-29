"use strict";

const studentName = document.querySelector("#student-name");
const studentRegistration = document.querySelector("#student-registration");
const studentDetails = document.querySelector("#student-details");
const profileStatus = document.querySelector("#profile-status");
const createWorkoutLink = document.querySelector("#create-workout-link");
const workoutList = document.querySelector("#workout-list");
const selectedRegistration = new URLSearchParams(window.location.search).get("matricula");

function appendDetail(label, value) {
    const term = document.createElement("dt");
    const description = document.createElement("dd");
    term.textContent = label;
    description.textContent = value || "Não informado";
    studentDetails.append(term, description);
}

function renderWorkout(workout) {
    const article = document.createElement("article");
    const heading = document.createElement("h3");
    const meta = document.createElement("p");
    const exercises = document.createElement("ul");

    article.className = "profile-workout";
    heading.textContent = workout.titulo;
    meta.textContent = `${workout.divisao} · Objetivo: ${workout.objetivo} · Criada em ${new Date(workout.criadaEm).toLocaleDateString("pt-BR")}`;
    exercises.className = "profile-workout__exercises";

    for (const exercise of workout.exercicios) {
        const item = document.createElement("li");
        const load = exercise.carga === "" ? "carga não informada" : `${exercise.carga} kg`;
        item.textContent = `${exercise.nome} — ${exercise.series} séries × ${exercise.repeticoes} repetições, ${load}, intervalo ${exercise.intervalo} s`;
        exercises.append(item);
    }

    article.append(heading, meta, exercises);
    if (workout.orientacoes) {
        const notes = document.createElement("p");
        notes.className = "profile-workout__notes";
        notes.textContent = `Orientações: ${workout.orientacoes}`;
        article.append(notes);
    }
    return article;
}

if (studentName && studentRegistration && studentDetails && profileStatus && createWorkoutLink && workoutList) {
    try {
        const students = window.AcademiaDemoStore.readStudents();
        const student = students.find((item) => item.matricula === selectedRegistration);

        if (!student) {
            studentName.textContent = "Aluno não encontrado";
            studentRegistration.textContent = "Confira se o cadastro ainda está disponível neste navegador.";
            profileStatus.textContent = "Não foi possível carregar o perfil solicitado.";
            createWorkoutLink.hidden = true;
            workoutList.textContent = "As fichas não podem ser exibidas sem um aluno válido.";
        } else {
            studentName.textContent = student.nome;
            studentRegistration.textContent = `Matrícula ${student.matricula}`;
            profileStatus.textContent = "Perfil carregado. Você pode criar uma ficha ou consultar as já cadastradas.";
            createWorkoutLink.href = `criarTreino.php?matricula=${encodeURIComponent(student.matricula)}`;
            appendDetail("Idade", `${student.idade} anos`);
            const sexLabels = {
                masculino: "Masculino",
                feminino: "Feminino",
                "nao-informado": "Prefiro não informar",
            };
            const formatNumber = (value) => new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 }).format(Number(value));
            appendDetail("Sexo", sexLabels[student.sexo] || student.sexo);
            appendDetail("Peso cadastrado", `${formatNumber(student.peso)} kg`);
            appendDetail("Altura", `${formatNumber(student.altura)} m`);
            appendDetail("E-mail", student.email);

            const workouts = window.AcademiaDemoStore.readWorkouts()
                .filter((workout) => workout.alunoMatricula === student.matricula);
            workoutList.replaceChildren();

            if (workouts.length === 0) {
                const emptyState = document.createElement("p");
                emptyState.className = "empty-state";
                emptyState.textContent = "Este aluno ainda não tem uma ficha de treino.";
                workoutList.append(emptyState);
            } else {
                for (const workout of workouts) {
                    workoutList.append(renderWorkout(workout));
                }
            }
        }
    } catch (error) {
        profileStatus.textContent = error.message;
        createWorkoutLink.hidden = true;
        workoutList.textContent = "Falha ao carregar os dados locais.";
    }
}
