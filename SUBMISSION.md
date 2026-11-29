# StudyLoad — итоговый Git-проект

StudyLoad строит учебное расписание из дедлайнов и дневного бюджета времени. Демонстрационный набор содержит вымышленные задания.

| Что посмотреть | Ссылка |
| --- | --- |
| Quality CI | [Workflow](https://github.com/kirillderyabin/studyload/actions/workflows/quality.yml) · [успешный запуск №7](https://github.com/kirillderyabin/studyload/actions/runs/46278039377) |
| Project CI | [Workflow](https://github.com/kirillderyabin/studyload/actions/workflows/project.yml) · [успешный запуск №6 с отчётом](https://github.com/kirillderyabin/studyload/actions/runs/46278039291) |
| Результат | [Скачать studyload-report](https://github.com/kirillderyabin/studyload/actions/runs/46278039291/artifacts/15316228248) |

На странице Project CI откройте **Summary**. В **Artifacts → studyload-report** доступны файлы **report.md** и **plan.json**. Задание **build-plan** создаёт и публикует их, а **verify-report** скачивает артефакт и проверяет содержимое. На демоданных распределено 340 из 370 минут. До дедлайна по Python не хватает 30 минут.

В первом рабочем запуске Project CI GitHub предупредил об устаревшем Node.js 20 в действиях для артефактов. Действия публикации и скачивания обновлены до версий с Node.js 24. Запуск №6 успешно прошёл оба задания.

Команды запуска и описание входных данных — в [README.md](README.md). Декларация использования ИИ — в [AI_MODELS.md](AI_MODELS.md).
