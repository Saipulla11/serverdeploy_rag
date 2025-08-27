import cv2, os, fitz, io
import numpy as np
from PIL import Image
from flask import Flask, request


def pdf_to_images(pdf_path):
    """Конвертирует PDF в список изображений"""
    doc = fitz.open(pdf_path)
    images = []
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        mat = fitz.Matrix(1.0, 1.0)  
        pix = page.get_pixmap(matrix=mat)
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))
        images.append(np.array(img)[:, :, ::-1])  # rgb to bgr
    
    doc.close()
    return images

def combined_orientation_detection(image):
    """Комбинированный детектор ориентации для одного изображения"""
    scores = []
    
    for angle in [0, 90]:
        if angle == 0:
            rotated = image.copy()
        else:
            k = angle // 90
            rotated = np.rot90(image, k=k)
        
        # Оценка 1: Горизонтальные грации
        gray = cv2.cvtColor(rotated, cv2.COLOR_BGR2GRAY)
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        edge_score = np.mean(np.abs(sobelx))
        
        # Оценка 2: Горизонтальные проекции
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        horizontal_proj = np.sum(binary, axis=1)
        proj_score = np.std(horizontal_proj)  # Высокое std = есть строки
        
        total_score = edge_score + proj_score * 0.1
        scores.append((angle, total_score))
        
        print(f"Угол {angle}°: границы={edge_score:.1f}, проекции={proj_score:.1f}, total={total_score:.1f}")
    
    # Выбираем лучший угол
    best_angle = max(scores, key=lambda x: round(x[1], 1))[0]
    
    if best_angle > 0:
        k = -best_angle // 90
        result = np.rot90(image, k=k)
        print(f"Выбран угол {best_angle}°")
        return result
    
    return image


def images_to_pdf(images, output_pdf_path):
    """Конвертирует список изображений обратно в PDF"""
    pil_images = []
    
    for img in images:
        # Конвертируем BGR (OpenCV) в RGB (PIL)
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb_img)
        pil_images.append(pil_img)
    # Сохраняем все изображения в один PDF
    if pil_images:
        pil_images[0].save(
            output_pdf_path,
            save_all=True,
            append_images=pil_images[1:],
            format='PDF',
            resolution=100.0
        )

def process_pdf(pdf_path, output_pdf_path):
    """Обрабатывает PDF файл и сохраняет результат в PDF"""
    # Читаем изображения из PDF
    print(f"Чтение PDF файла: {pdf_path}")
    images = pdf_to_images(pdf_path)
    print(f"Найдено {len(images)} страниц")
    
    # Обрабатываем каждую страницу
    corrected_images = []
    for i, img in enumerate(images):
        print(f"\n--- Обработка страницы {i+1} ---")
        corrected_img = combined_orientation_detection(img)
        corrected_images.append(corrected_img)
        print(f"Страница {i+1} обработана")
    
    # Сохраняем результат обратно в PDF
    print(f"\nСохранение результата в: {output_pdf_path}")
    images_to_pdf(corrected_images, output_pdf_path)
    print("Готово!")

def process_pdf_with_temp_files(pdf_path, output_pdf_path):
    """
    Альтернативный метод с временными файлами
    Более надежный для больших документов
    """
    doc = fitz.open(pdf_path)
    print(f"Чтение PDF файла: {pdf_path}")
    print(f"Найдено {len(doc)} страниц")
    
    temp_dir = "temp_orientation_correction"
    os.makedirs(temp_dir, exist_ok=True)
    
    corrected_images = []
    
    for page_num in range(len(doc)):
        print(f"\n--- Обработка страницы {page_num + 1} ---")
        
        # Конвертируем страницу в изображение
        page = doc.load_page(page_num)
        mat = fitz.Matrix(2.0, 2.0)
        pix = page.get_pixmap(matrix=mat)
        img_data = pix.tobytes("png")
        
        # Загружаем в OpenCV
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Определяем ориентацию
        corrected_img = combined_orientation_detection(img)
        corrected_images.append(corrected_img)
        
        print(f"Страница {page_num + 1} обработана")
    
    doc.close()
    
    # Сохраняем результат
    print(f"\nСохранение результата в: {output_pdf_path}")
    images_to_pdf(corrected_images, output_pdf_path)
    
    # Очищаем временные файлы
    for file in os.listdir(temp_dir):
        os.remove(os.path.join(temp_dir, file))
    os.rmdir(temp_dir)
    
    print("Готово!")


if __name__ == "__main__":
    input_file, output_file = 'input.pdf', 'out.pdf'
    
    process_pdf_with_temp_files(input_file, output_file)
    
    # app.run(host='127.0.0.1', debug=False)