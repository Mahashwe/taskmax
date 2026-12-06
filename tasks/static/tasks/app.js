(function () {
    function api(url, options) {
        return fetch(url, Object.assign({ headers: { "Content-Type": "application/json" } }, options));
    }

    function escapeHtml(value) {
        const node = document.createElement("div");
        node.textContent = value == null ? "" : String(value);
        return node.innerHTML;
    }

    function priorityClass(priority) {
        return "priority-" + (priority ? priority.toLowerCase() : "none");
    }

    async function loadHome() {
        const list = document.getElementById("task-list");
        const response = await api("/api/tasks/");
        if (!response.ok) {
            list.innerHTML = '<div class="empty-state">Could not load tasks.</div>';
            return;
        }
        const tasks = await response.json();
        if (!tasks.length) {
            list.innerHTML = '<div class="empty-state">No tasks yet. Create one to get started.</div>';
            return;
        }

        list.innerHTML = tasks.map(function (task) {
            const priorityLabel = task.priority || "Not set";
            return '<article class="task-card' + (task.completed ? ' completed' : '') + '">' +
                '<div class="task-card-header">' +
                    '<div><h2 class="task-title">' + escapeHtml(task.title) + '</h2>' +
                    '<p class="task-description">' + escapeHtml(task.description) + '</p></div>' +
                    '<span class="priority-badge ' + priorityClass(task.priority) + '">' + escapeHtml(priorityLabel) + '</span>' +
                '</div>' +
                '<div class="task-meta"><span class="status">' + (task.completed ? "Completed" : "Not completed") + '</span></div>' +
                '<div class="task-actions">' +
                    '<label><input type="checkbox" class="complete-toggle" data-id="' + task.id + '" ' + (task.completed ? "checked" : "") + '> ' +
                    (task.completed ? "Mark incomplete" : "Mark complete") + '</label>' +
                    '<a class="button" href="/task/' + task.id + '/edit/">Edit</a>' +
                    '<a class="button button-secondary" href="/task/' + task.id + '/analyze/">Analyze with AI</a>' +
                '</div></article>';
        }).join("");

        list.querySelectorAll(".complete-toggle").forEach(function (checkbox) {
            checkbox.addEventListener("change", async function () {
                await api("/api/tasks/" + checkbox.dataset.id + "/", {
                    method: "PATCH",
                    body: JSON.stringify({ completed: checkbox.checked })
                });
                loadHome();
            });
        });
    }

    function showFieldErrors(errors) {
        ["title", "description", "priority"].forEach(function (field) {
            const element = document.getElementById(field + "-error");
            element.textContent = errors[field] ? errors[field].join(" ") : "";
        });
    }

    async function loadForm(taskId) {
        if (!taskId) return;
        const response = await api("/api/tasks/" + taskId + "/");
        if (!response.ok) {
            document.getElementById("form-message").textContent = "Could not load this task.";
            return;
        }
        const task = await response.json();
        document.getElementById("title").value = task.title;
        document.getElementById("description").value = task.description;
        document.getElementById("priority").value = task.priority;
    }

    async function setupForm() {
        const shell = document.querySelector('[data-page="form"]');
        const taskId = shell.dataset.taskId;
        await loadForm(taskId);
        const form = document.getElementById("task-form");
        form.addEventListener("submit", async function (event) {
            event.preventDefault();
            showFieldErrors({});
            const payload = {
                title: document.getElementById("title").value,
                description: document.getElementById("description").value,
                priority: document.getElementById("priority").value
            };
            const response = await api(taskId ? "/api/tasks/" + taskId + "/" : "/api/tasks/", {
                method: taskId ? "PATCH" : "POST",
                body: JSON.stringify(payload)
            });
            if (response.ok) {
                window.location.href = "/";
                return;
            }
            showFieldErrors(await response.json());
        });

        const deleteButton = document.getElementById("delete-task");
        if (deleteButton) {
            deleteButton.addEventListener("click", async function () {
                if (!confirm("Delete this task?")) return;
                const response = await api("/api/tasks/" + taskId + "/", { method: "DELETE" });
                if (response.ok) window.location.href = "/";
            });
        }
    }

    async function setupAnalysis() {
        const shell = document.querySelector('[data-page="analysis"]');
        const taskId = shell.dataset.taskId;
        const statusElement = document.getElementById("analysis-status");
        const content = document.getElementById("analysis-content");
        const errorState = document.getElementById("analysis-error");
        let currentAnalysis = null;

        async function loadTask() {
            const response = await api("/api/tasks/" + taskId + "/");
            if (!response.ok) return;
            const task = await response.json();
            document.getElementById("analysis-task-title").textContent = task.title;
            document.getElementById("analysis-task-description").textContent = task.description;
        }

        function showAnalysis(analysis) {
            currentAnalysis = analysis;
            document.getElementById("suggested-priority").textContent = analysis.suggested_priority;
            document.getElementById("suggested-priority").className = "priority-badge " + priorityClass(analysis.suggested_priority);
            document.getElementById("estimated-hours").textContent = analysis.estimated_hours + " hours";
            const steps = document.getElementById("analysis-steps");
            steps.innerHTML = analysis.steps.map(function (step) {
                return "<li>" + escapeHtml(step) + "</li>";
            }).join("");
            document.getElementById("analysis-reason").textContent = analysis.reason;
            statusElement.hidden = true;
            errorState.hidden = true;
            content.hidden = false;
        }

        async function runAnalysis(useSaved) {
            content.hidden = true;
            errorState.hidden = true;
            statusElement.hidden = false;
            statusElement.textContent = useSaved
                ? "Loading saved analysis..."
                : "Contacting Gemini. This may take a little while...";
            const url = useSaved
                ? "/api/tasks/" + taskId + "/analysis/"
                : "/api/tasks/" + taskId + "/analyze/";
            let response;
            try {
                response = await api(url, { method: useSaved ? "GET" : "POST" });
            } catch (error) {
                statusElement.hidden = true;
                errorState.hidden = false;
                return;
            }
            if (!response.ok) {
                statusElement.hidden = true;
                errorState.hidden = false;
                return;
            }
            const data = await response.json();
            const analysis = useSaved ? data.analysis : data;
            if (analysis) {
                showAnalysis(analysis);
            } else {
                await runAnalysis(false);
            }
        }

        await loadTask();
        await runAnalysis(true);

        document.getElementById("apply-priority").addEventListener("click", async function () {
            if (!currentAnalysis) return;
            const response = await api("/api/tasks/" + taskId + "/", {
                method: "PATCH",
                body: JSON.stringify({ priority: currentAnalysis.suggested_priority })
            });
            if (response.ok) {
                document.getElementById("analysis-success").textContent =
                    "Priority updated to " + currentAnalysis.suggested_priority + ".";
            }
        });
        document.getElementById("run-analysis").addEventListener("click", function () { runAnalysis(false); });
        document.getElementById("retry-analysis").addEventListener("click", function () { runAnalysis(false); });
    }

    document.addEventListener("DOMContentLoaded", function () {
        const page = document.querySelector("[data-page]");
        if (!page) return;
        if (page.dataset.page === "home") loadHome();
        if (page.dataset.page === "form") setupForm();
        if (page.dataset.page === "analysis") setupAnalysis();
    });
})();
