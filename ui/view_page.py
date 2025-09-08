import flet as ft
from .components.file_pickers import FilePickerManager
from .handlers.picker_handlers import create_save_image_handler
from .state.app_state import AppState
import cv2
from core.grid_utils import (
    create_coordinate_grid, normalize_grid_coordinates, compute_remap_maps,
    apply_remap, visualize_grid, visualize_boundary_points,
    preprocess_edges, build_fast_mesh_function, CvColors
)
import numpy as np
import os
import time


# Создает загрузкe с прогресс-кольцом и текстом
def create_loading_overlay():
    return ft.Stack([
        # Полупрозрачный темный фон
        ft.Container(
            bgcolor=ft.colors.with_opacity(0.7, ft.colors.BLACK),
            border_radius=5,
            expand=True
        ),
        # Контейнер с индикатором загрузки и текстом
        ft.Container(
            content=ft.Column([
                ft.ProgressRing(width=40, height=40, stroke_width=4),
                ft.Text("Обработка...", color=ft.colors.WHITE)
            ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            expand=True,
            alignment=ft.alignment.center
        )
    ])


def process_on_tab_change(page: ft.Page, image_stack_left: ft.Stack,
                          image_stack_right: ft.Stack, state: AppState):
    # Обновляем источники изображений на текущее изображение из состояния
    image_stack_left.controls[0].src = state.current_image_path
    image_stack_right.controls[0].src = state.current_image_path

    # Создаем и добавляем оверлеи загрузки
    loading_overlay_left = create_loading_overlay()
    loading_overlay_right = create_loading_overlay()

    image_stack_left.controls.append(loading_overlay_left)
    image_stack_right.controls.append(loading_overlay_right)

    page.update()  # Обновляем UI для отображения оверлеев

    # Загружаем изображение для обработки
    image = cv2.imread(state.current_image_path)

    # Определяем пути для сохранения результатов
    script_dir = os.path.dirname(os.path.dirname(__file__))
    output_image_path = os.path.join(script_dir, "storage", "output_image.png")  # Путь для исправленного изображения
    visualization_path = os.path.join(script_dir, "storage", "visualization.png")  # Путь для визуализации сетки

    # Получаем размеры изображения
    height, width = image.shape[:2]

    # Создаем координатную сетку
    grid = create_coordinate_grid(height, width)

    # Нормализуем координаты сетки
    normalized_grid = normalize_grid_coordinates(grid, width, height)

    # Предобрабатываем краевые точки
    prep_edge_top, prep_edge_bottom, prep_edge_left, prep_edge_right = preprocess_edges(**state.edge_points_lists)

    # Строим функцию сетки для ремаппинга
    mesh_func = build_fast_mesh_function(prep_edge_top, prep_edge_bottom, prep_edge_left, prep_edge_right)

    # Создаем визуализацию сетки на изображении
    visualization = visualize_grid(
        image,
        mesh_func,
        n_points=10,
        color_horizontal=CvColors.RED,  # Красный для горизонтальных линий
        color_vertical=CvColors.BLUE  # Синий для вертикальных линий
    )

    # Визуализируем граничные точки разными цветами
    edge_points = [prep_edge_top, prep_edge_bottom, prep_edge_left, prep_edge_right]
    colors = [CvColors.RED, CvColors.BLUE, CvColors.GREEN, CvColors.ORANGE]
    visualization = visualize_boundary_points(visualization, edge_points, colors)

    # Сохраняем и отображаем визуализацию
    cv2.imwrite(visualization_path, visualization)
    image_stack_left.controls[0].src = visualization_path
    page.update()

    # Убираем оверлей загрузки слева
    if len(image_stack_left.controls) > 1:
        image_stack_left.controls.pop()
    page.update()

    # Вычисляем карты ремаппинга и применяем коррекцию
    map_x, map_y = compute_remap_maps(mesh_func, normalized_grid)
    result = apply_remap(image, map_x, map_y)

    # Сохраняем и отображаем результат коррекции
    cv2.imwrite(output_image_path, result)
    image_stack_right.controls[0].src = output_image_path
    page.update()

    # Убираем оверлей загрузки справа
    if len(image_stack_right.controls) > 1:
        image_stack_right.controls.pop()
    page.update()


def create_view_page_content(page: ft.Page, image_stack_left: ft.Stack,
                             image_stack_right: ft.Stack, state: AppState):
    # Высота контейнеров с изображениями
    STACK_IMAGE_HEIGHT = page.height * 0.7

    # Создаем менеджер файловых диалогов
    picker_manager = FilePickerManager(page)

    # Создаем обработчик для сохранения изображения
    image_control = None
    if len(image_stack_right.controls) > 0:
        image_control = image_stack_right.controls[0]  # Берем первое изображение из стека справа

    save_image_handler = create_save_image_handler(
        picker_manager, page, image_control
    )

    # Создаем кнопку сохранения изображения
    save_image_button = ft.ElevatedButton(
        "Сохранить изображение",
        on_click=save_image_handler  # Обработчик сохранения
    )

    # Строка с элементами управления - выравниваем кнопки
    controls_row = ft.Row([
        # Пустой контейнер для выравнивания кнопок по центру
        ft.Container(width=page.width * 0.45),
        # Группа кнопок управления
        ft.Row([
            save_image_button,  # Кнопка сохранения
        ], spacing=10)  # Расстояние между кнопками
    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)  # Распределение пространства

    # Строка с двумя изображениями рядом
    images_row = ft.Row([
        # Контейнер для левого изображения (визуализация сетки)
        ft.Container(
            content=image_stack_left,
            expand=True,
            border=ft.border.all(1, ft.Colors.GREY_400),
            border_radius=5,
            padding=5
        ),
        # Контейнер для правого изображения (результат коррекции)
        ft.Container(
            content=image_stack_right,
            expand=True,
            border=ft.border.all(1, ft.Colors.GREY_400),
            border_radius=5,
            padding=5
        )
    ], expand=True)  # Растягивается на всю доступную высоту

    # Cобираем все элементы в колонку
    content = ft.Column([
        controls_row,
        images_row
    ], expand=True)

    return content