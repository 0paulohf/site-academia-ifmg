"use strict";

const studentList = document.querySelector("#student-list");
const studentSearch = document.querySelector("#student-search");
const searchStatus = document.querySelector("#search-status");
const studentItems = studentList ? [...studentList.querySelectorAll("[data-student]")] : [];
const noSearchResults = document.querySelector("#no-search-results");

function normalize(value) {
    return value
        .trim()
        .toLocaleLowerCase("pt-BR")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "");
}

if (studentSearch && searchStatus && studentItems.length > 0) {
    const filterStudents = () => {
        const query = normalize(studentSearch.value);
        let visibleCount = 0;

        for (const student of studentItems) {
            const matches = normalize(student.dataset.search).includes(query);
            student.hidden = !matches;
            if (matches) {
                visibleCount += 1;
            }
        }

        if (noSearchResults) {
            noSearchResults.hidden = visibleCount > 0;
        }

        searchStatus.textContent = query
            ? visibleCount === 0
                ? "Nenhum aluno corresponde à busca."
                : `${visibleCount} ${visibleCount === 1 ? "aluno encontrado" : "alunos encontrados"}.`
            : `${studentItems.length} ${studentItems.length === 1 ? "aluno cadastrado" : "alunos cadastrados"}.`;
    };

    filterStudents();
    studentSearch.addEventListener("input", filterStudents);
}
