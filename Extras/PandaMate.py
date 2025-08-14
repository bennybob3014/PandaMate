import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QColorDialog, QComboBox
)
from PyQt6.QtGui import QPixmap, QPainter, QPen, QColor, QImage
from PyQt6.QtCore import Qt, QPoint, QRect

# --- Flood fill function ---
def flood_fill(image: QImage, x: int, y: int, new_color: QColor):
    target_color = image.pixelColor(x, y)
    if target_color == new_color:
        return

    stack = [(x, y)]
    while stack:
        cx, cy = stack.pop()
        if cx < 0 or cy < 0 or cx >= image.width() or cy >= image.height():
            continue
        if image.pixelColor(cx, cy) != target_color:
            continue
        image.setPixelColor(cx, cy, new_color)
        stack.extend([
            (cx + 1, cy), (cx - 1, cy),
            (cx, cy + 1), (cx, cy - 1)
        ])

# --- DrawingCanvas ---
class DrawingCanvas(QWidget):
    def __init__(self, width=800, height=600):
        super().__init__()
        self.setFixedSize(width, height)
        self.image = QPixmap(width, height)
        self.image.fill(QColor("white"))

        self.last_point = QPoint()
        self.start_point = QPoint()
        self.drawing = False
        self.pen_color = QColor("black")
        self.pen_width = 5
        self.current_tool = "Brush"

        self.undo_stack = []
        self.max_undos = 20
        self.temp_image = None

    # --- Undo ---
    def save_undo(self):
        if len(self.undo_stack) >= self.max_undos:
            self.undo_stack.pop(0)
        self.undo_stack.append(self.image.copy())

    def undo(self):
        if self.undo_stack:
            self.image = self.undo_stack.pop()
            self.update()

    # --- Mouse Events ---
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.start_point = event.position().toPoint()
            self.last_point = event.position().toPoint()
            self.drawing = True
            self.save_undo()

            if self.current_tool == "Fill Brush":
                img = self.image.toImage()
                pos = event.position().toPoint()
                flood_fill(img, pos.x(), pos.y(), self.pen_color)
                self.image = QPixmap.fromImage(img)
                self.update()

    def mouseMoveEvent(self, event):
        if self.drawing:
            if self.current_tool in ["Brush", "Eraser"]:
                painter = QPainter(self.image)
                pos = event.position().toPoint()
                if self.current_tool == "Brush":
                    painter.setPen(QPen(self.pen_color, self.pen_width))
                    painter.drawLine(self.last_point, pos)
                elif self.current_tool == "Eraser":
                    painter.setPen(QPen(QColor("white"), self.pen_width))
                    painter.drawLine(self.last_point, pos)
                self.last_point = pos
                painter.end()
            else:
                # Live preview for shapes
                self.temp_image = self.image.copy()
                self.draw_shape(self.temp_image, event.position().toPoint())
            self.update()

    def mouseReleaseEvent(self, event):
        if self.drawing:
            if self.current_tool not in ["Brush", "Eraser", "Fill Brush"]:
                self.draw_shape(self.image, event.position().toPoint())
            self.drawing = False
            self.temp_image = None
            self.update()

    # --- Draw shapes helper ---
    def draw_shape(self, pixmap, end_point):
        painter = QPainter(pixmap)
        pen = QPen(self.pen_color, self.pen_width)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        rect = QRect(self.start_point, end_point)

        if self.current_tool == "Rectangle":
            painter.drawRect(rect)
        elif self.current_tool == "Ellipse":
            painter.drawEllipse(rect)
        elif self.current_tool == "Line":
            painter.drawLine(self.start_point, end_point)
        elif self.current_tool == "Circle":
            size = min(abs(rect.width()), abs(rect.height()))
            rect.setWidth(size)
            rect.setHeight(size)
            painter.drawEllipse(rect)
        painter.end()

    # --- Painting ---
    def paintEvent(self, event):
        painter = QPainter(self)
        if self.temp_image:
            painter.drawPixmap(0, 0, self.temp_image)
        else:
            painter.drawPixmap(0, 0, self.image)

    # --- Tools ---
    def set_pen_color(self, color):
        self.pen_color = color

    def set_pen_width(self, width):
        self.pen_width = width

    def set_tool(self, tool_name):
        self.current_tool = tool_name

    def clear_canvas(self):
        self.save_undo()
        self.image.fill(QColor("white"))
        self.update()


# --- Pandamate Main Window ---
class Pandamate(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pandamate")
        self.setGeometry(100, 100, 1000, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QHBoxLayout()
        central_widget.setLayout(layout)

        # Left panel
        left_panel = QVBoxLayout()
        layout.addLayout(left_panel, 1)

        # Tool selector
        self.tool_combo = QComboBox()
        self.tool_combo.addItems([
            "Brush", "Eraser", "Fill Brush", "Rectangle", "Ellipse", "Line", "Circle"
        ])
        self.tool_combo.currentTextChanged.connect(self.change_tool)
        left_panel.addWidget(self.tool_combo)

        # Color picker
        self.color_btn = QPushButton("Pen Color")
        self.color_btn.clicked.connect(self.choose_color)
        left_panel.addWidget(self.color_btn)

        # Pen width buttons
        for w in [5, 10, 20]:
            btn = QPushButton(f"Brush Width: {w}")
            btn.clicked.connect(lambda _, width=w: self.canvas.set_pen_width(width))
            left_panel.addWidget(btn)

        # Undo button
        self.undo_btn = QPushButton("Undo")
        self.undo_btn.clicked.connect(self.undo_canvas)
        left_panel.addWidget(self.undo_btn)

        # Clear canvas
        self.clear_btn = QPushButton("Clear Canvas")
        self.clear_btn.clicked.connect(self.clear_canvas)
        left_panel.addWidget(self.clear_btn)

        # Canvas
        self.canvas = DrawingCanvas(800, 600)
        layout.addWidget(self.canvas, 3)

    # --- Button Actions ---
    def change_tool(self, tool_name):
        self.canvas.set_tool(tool_name)

    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.canvas.set_pen_color(color)

    def undo_canvas(self):
        self.canvas.undo()

    def clear_canvas(self):
        self.canvas.clear_canvas()


# --- Run Application ---
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Pandamate()
    window.show()
    sys.exit(app.exec())
