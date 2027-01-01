# Находим объекты на изображении

[Текст](content.md) · [Ноутбук](notebook.ipynb) · [Координаты рамки](media/box-coordinates.svg) · [Схема](media/detection-flow.svg)

Без загрузки весов можно проверить, сколько раз детектор обвёл одну ложку, и сравнить два способа отбора рамок на сохранённых результатах.

Для опыта с Faster R-CNN и Mask R-CNN [подготовьте среду](../README.md#как-повторить-опыты), распакуйте [архив](../images.zip) и задайте `run_model = True`. Сравните [рамки](media/result-1.png) и [маску](media/result-2.png) на фотографии `data/coffee.png`.
