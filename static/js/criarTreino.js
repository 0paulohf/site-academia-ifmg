"use strict";

const workoutForm = document.querySelector("#workout-form");
const workoutStatus = document.querySelector("#workout-status");
const exerciseList = document.querySelector("#exercise-list");
const exerciseTemplate = document.querySelector("#exercise-template");
const addExerciseButton = document.querySelector("#add-exercise");
const divisionSelect = document.querySelector("#workout-division");
const customDivisionField = document.querySelector("#custom-division-field");
const customDivisionInput = document.querySelector("#custom-division");
const maxExercises = 20;

function updateExerciseHeadings() {
    const exercises = [...exerciseList.querySelectorAll(".exercise-row")];
    exercises.forEach((exercise, index) => {
        exercise.querySelector(".exercise-row__heading h2").textContent = `Exercício ${index + 1}`;
        exercise.querySelector(".remove-exercise").disabled = exercises.length === 1;
    });
}

function addExercise() {
    if (exerciseList.children.length >= maxExercises) {
        workoutStatus.textContent = `É possível adicionar até ${maxExercises} exercícios por ficha.`;
        workoutStatus.hidden = false;
        return;
    }

    const exercise = exerciseTemplate.content.firstElementChild.cloneNode(true);
    const index = exerciseList.children.length + 1;

    exercise.querySelectorAll("[data-field]").forEach((control) => {
        const controlId = `exercise-${index}-${control.dataset.field}`;
        control.id = controlId;
        control.closest(".field").querySelector("label").htmlFor = controlId;
    });

    exercise.querySelector(".remove-exercise").addEventListener("click", () => {
        exercise.remove();
        updateExerciseHeadings();
    });

    exerciseList.append(exercise);
    updateExerciseHeadings();
}

if (workoutForm && workoutStatus && exerciseList && exerciseTemplate && addExerciseButton && divisionSelect && customDivisionField && customDivisionInput) {
    addExercise();

    divisionSelect.addEventListener("change", () => {
        const isCustom = divisionSelect.value === "Outra";
        customDivisionField.hidden = !isCustom;
        customDivisionInput.required = isCustom;
        if (!isCustom) {
            customDivisionInput.value = "";
        }
    });

    addExerciseButton.addEventListener("click", () => {
        workoutStatus.hidden = true;
        workoutStatus.textContent = "";
        addExercise();
    });

    workoutForm.addEventListener("submit", (event) => {
        event.preventDefault();
        workoutStatus.hidden = true;
        workoutStatus.textContent = "";

        if (!workoutForm.reportValidity()) {
            return;
        }

        workoutStatus.dataset.state = "notice";
        workoutStatus.textContent = "Ficha validada. O salvamento ainda não está disponível.";
        workoutStatus.hidden = false;
    });
}
