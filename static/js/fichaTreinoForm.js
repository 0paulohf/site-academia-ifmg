"use strict";

const exerciseList = document.querySelector("#exercise-list");
const exerciseTemplate = document.querySelector("#exercise-template");
const addExerciseButton = document.querySelector("#add-exercise");
const totalFormsInput = document.querySelector('[name="exercicios-TOTAL_FORMS"]');

if (exerciseList && exerciseTemplate && addExerciseButton && totalFormsInput) {
    addExerciseButton.addEventListener("click", () => {
        const index = Number(totalFormsInput.value);
        const markup = exerciseTemplate.innerHTML.replaceAll("__prefix__", String(index));
        const wrapper = document.createElement("div");
        wrapper.innerHTML = markup.trim();
        const exercise = wrapper.firstElementChild;
        const heading = exercise.querySelector(".exercise-row__heading h2");

        heading.textContent = `Exercício ${index + 1}`;
        exerciseList.append(exercise);
        totalFormsInput.value = String(index + 1);
        exercise.querySelector("input, textarea, select").focus();
    });
}
