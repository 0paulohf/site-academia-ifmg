"use strict";

(() => {
    const keys = {
        students: "academia-ifmg:students",
        workouts: "academia-ifmg:workouts",
    };

    function readList(key) {
        let value;

        try {
            const stored = localStorage.getItem(key);
            value = stored === null ? [] : JSON.parse(stored);
        } catch (error) {
            throw new Error(`Não foi possível ler os dados de demonstração: ${error.message}`);
        }

        if (!Array.isArray(value)) {
            throw new Error("Os dados de demonstração estão inválidos. Limpe os dados do site e tente novamente.");
        }

        return value;
    }

    function writeList(key, value) {
        try {
            localStorage.setItem(key, JSON.stringify(value));
        } catch (error) {
            throw new Error(`Não foi possível salvar os dados neste navegador: ${error.message}`);
        }
    }

    window.AcademiaDemoStore = Object.freeze({
        readStudents: () => readList(keys.students),
        writeStudents: (students) => writeList(keys.students, students),
        readWorkouts: () => readList(keys.workouts),
        writeWorkouts: (workouts) => writeList(keys.workouts, workouts),
    });
})();
