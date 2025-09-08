import flet as ft
from .state.app_state import AppState
from .components.image_display import ImageDisplay
from .components.control_panel_component import ControlPanelComponent
from .components.file_pickers import FilePickerManager
from .handlers.file_handlers import handle_clear
from .handlers.picker_handlers import (
    create_image_upload_handler,
    create_save_points_handler,
    create_load_points_handler
)
from .handlers.grid_handlers import update_grid_if_needed, handle_grid_toggle


def create_main_page_content(page: ft.Page, state: AppState):
    """
    Создает содержимое для режима редактирования/ввода точек.

    Args:
        page: Объект страницы Flet
        state: Состояние приложения с данными изображения и точек

    Returns:
        ft.Container: Содержимое страницы редактирования
    """

    # Константы
    STACK_IMAGE_HEIGHT = page.height * 0.7  # Высота области изображения (70% высоты страницы)

    # Создаем менеджер FilePicker'ов для работы с файловыми диалогами
    picker_manager = FilePickerManager(page)

    # Создаем компонент отображения изображения и панель управления
    # Обработчики событий будут установлены позже
    image_display = ImageDisplay(
        state=state,
        height=STACK_IMAGE_HEIGHT,
        on_point_added=None  # Установим обработчик позже
    )

    # Создаем компонент панели управления
    control_panel = ControlPanelComponent(state=state)

    # Функция для обновления интерфейса при добавлении новой точки
    # Обработчик добавления точки
    def handle_point_added():
        control_panel.update_coords_text()  # Обновляем отображение координат
        control_panel.update_button_states()  # Обновляем состояния кнопок
        update_grid_if_needed(state, image_display, page)  # Обновляем сетку если нужно
        page.update()  # Обновляем страницу

    # Устанавливаем обработчик добавления точки в компонент отображения изображения
    image_display.on_point_added = handle_point_added

    # Создаем обработчики для FilePicker операций
    upload_handler = create_image_upload_handler(
        picker_manager, state, image_display, control_panel, page
    )

    save_handler = create_save_points_handler(
        picker_manager, state, page
    )

    load_handler = create_load_points_handler(
        picker_manager, state, image_display, control_panel, page
    )

    # Создаем обработчик для очистки точек
    clear_handler = handle_clear(state, image_display, control_panel, page)

    # Устанавливаем обработчики событий для панели управления
    control_panel.set_handlers(
        on_upload=upload_handler,  # Обработчик загрузки изображения
        on_clear=clear_handler,  # Обработчик очистки точек
        on_save=save_handler,  # Обработчик сохранения точек
        on_load=load_handler,  # Обработчик загрузки точек
        on_grid_toggle=lambda e: handle_grid_toggle(e, state, image_display, page)  # Обработчик переключения сетки
    )

    # Основной контент страницы редактирования
    content = ft.Row([
        # Левая колонка с изображением
        ft.Container(
            content=image_display.container,  # Контейнер с компонентом отображения изображения
            width=page.width * 0.47,
            height=STACK_IMAGE_HEIGHT,
            alignment=ft.alignment.center  # Выравнивание по центру
        ),

        # Правая колонка с элементами управления
        ft.Column([
            # Заголовок выбора границы
            ft.Text("Выберите границу:", size=16),
            # Селектор границы (верхняя, нижняя, левая, правая)
            control_panel.border_selector,

            # Ряд кнопок для загрузки и очистки
            ft.Row([
                control_panel.upload_button,  # Кнопка загрузки изображения
                control_panel.clear_button  # Кнопка очистки точек
            ], spacing=10, wrap=True),  # Расстояние между кнопками 10px, перенос при необходимости

            # Ряд кнопок для сохранения и загрузки точек
            ft.Row([
                control_panel.save_button,  # Кнопка сохранения точек
                control_panel.load_button  # Кнопка загрузки точек
            ], spacing=10, wrap=True),

            # Чекбокс для отображения/скрытия сетки
            control_panel.show_grid_checkbox,

            # Заголовок для отображения координат
            ft.Text("Координаты точек:", size=16),

            # Контейнер с отображением координат точек
            control_panel.coords_container,
        ],
            spacing=20,  # Расстояние между элементами 20px
            width=page.width * 0.5,  # Ширина 50% от ширины страницы
            height=STACK_IMAGE_HEIGHT)
    ],
        spacing=20  # Расстояние между колонками 20px
    )

    return content