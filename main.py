import math
import tkinter as tk
from tkinter import messagebox
import queue
import numpy as np

# Создание окна
root = tk.Tk()
root.attributes('-fullscreen', True)

# Функция для остановки моделирования и закрытия окна
def close_window(event):
    root.destroy()

# Привязываем функцию к событию нажатия клавиши "Escape"
root.bind('<Escape>', close_window)

# Создание фреймов для полей ввода и отображения СМО
input_frame = tk.Frame(root)
input_frame.pack(side=tk.TOP)
smo_frame = tk.Frame(root)
smo_frame.pack(side=tk.BOTTOM)

def calculate_and_show():
    try:
        n = int(entry_n.get())
        m = int(entry_m.get())
        λ = float(entry_λ.get())
        t_average_channel_service_time = float(entry_μ.get())
        t_ozh = float(entry_t_ozh.get())
    except ValueError:
        messagebox.showerror("Ошибка ввода", "Пожалуйста, введите корректные значения.")
        return

    ρ, v, β, p0, p, pn, ротк, Q, A , p_queue, L_queue, t_smo = calculate_SMO(n, m, λ, t_average_channel_service_time, t_ozh)

    result = f"""
    Коэффициент загрузки СМО: {ρ}
    Интенсивность потока ухода заявок из очереди: {v}
    β отношение интенсивности потока ухода заявок из очереди (v) к среднему времени обслуживания (μ) = {β}
    Вероятность того, что все каналы обслуживания свободны: {p0}
    Вероятности занятости 1...n мастеров: {p}
    Вероятности того, что в очереди 1...m заявок: {pn}
    Вероятность отказа в обслуживании: {ротк}
    Относительная пропускная способность: {Q}
    Абсолютная пропускная способность: {A}
    Вероятности образования очереди: {p_queue}
    Среднее число заявок в очереди: {L_queue}
    Среднее время пребывания в системе (часов): {t_smo}
    """

    messagebox.showinfo("Результаты", result)

def calculate_SMO(n, m, λ, t_average_channel_service_time, t_ozh):
    μ = 1 / t_average_channel_service_time
    ρ = λ / μ  # Коэффициент загрузки СМО
    v = 1 / t_ozh  # Интенсивность потока ухода заявок из очереди
    β = v / μ  # отношение интенсивности потока ухода заявок из очереди (v) к среднему времени обслуживания (μ)
    p0 = 0  # Вероятность того, что все каналы обслуживания свободны
    p01 = 0  # первое слагаемое вероятности того, что все каналы обслуживания свободны
    p02 = 0  # второе слагаемое вероятности того, что все каналы обслуживания свободны
    p_queue = 0  # Вероятности образования очереди
    L_queue = 0 #Среднее число заявок в очереди

    # Вероятность того, что все каналы обслуживания свободны
    for k in range(n+1):
        p01 += (λ / μ)**k / math.factorial(k)
    znamp02 = list()
    znamp02.append(3 + 1 * v / μ)
    for k in range(2, m+1):
        znamp02.append(znamp02[k-2] * (n + k * v / μ))
    for k in range(1, m+1):
        p02 += (λ / μ)**k / znamp02[k-1]
    p02 = p02 * (λ / μ)**n / math.factorial(n)
    p0 = (p01 + p02)**(-1)

    # Вероятности занятости 1...n каналов
    p = [ρ**i / math.factorial(i) * p0 for i in range(1, n+1)]
    
    # Вероятности того, что в очереди 1...m заявок
    pn = [p[-1]* (λ / μ)**(i+1) / znamp02[i] for i in range(m)]

    # Вероятность отказа в обслуживании
    ротк = pn[-1]

    # Относительная пропускная способность
    Q = 1 - ротк

    # Абсолютная пропускная способность
    A = λ * Q

    # Вероятности образования очереди
    for k in range(1, m):
        p_queue += (λ / μ)**k / znamp02[k-1]
    p_queue = pn[-1] * (1 + p_queue)

    # Среднее число заявок в очереди
    L_queue = sum([i * pn[i-1] for i in range(1, m+1)])

    # Среднее время пребывания в системе
    t_smo = Q / μ + t_ozh

    return ρ, v, β, p0, p, pn, ротк, Q, A, p_queue, L_queue, t_smo

# Инициализация времени
time = 0

# Идентификатор задачи обновления
update_id = None

next_arrival_time = None

# Функция для обновления состояния СМО
def update_smo():
    global service_channels, service_queue, time, num_channels, queue_capacity, waiting_time_limit, arrival_rate, service_rate, update_id, service_queue_waiting, next_arrival_time

    # Обновление времени
    time += 1  # увеличиваем время на одну секунду

    # Проверка, пришла ли новая заявка
    if next_arrival_time == None:
        
        next_arrival_time = np.random.randint( 0.5 * 3600 / arrival_rate, 1.5 * 3600 / arrival_rate)
        
    if time >= next_arrival_time and not service_queue.full():
        service_time = np.random.randint(0.5 * 3600 * service_rate, 1.5 * 3600 * service_rate)
        waiting_time = np.random.randint(0.5 * 3600 * waiting_time_limit, 1.5 * 3600 * waiting_time_limit)
        service_queue.put(service_time)
        service_queue_waiting.append(waiting_time)
        # Генерируем время прихода следующей заявки
        next_arrival_time = time + np.random.randint( 0.5 * 3600 / arrival_rate, 1.5 * 3600 / arrival_rate)

        # Обновление каналов обслуживания
    for i in range(num_channels):
        if service_channels[i] <= 0 and not service_queue.empty():
            # Если канал свободен и в очереди есть заявки, начинаем обслуживание
            service_channels[i] = service_queue.get()
            service_queue_waiting.pop(0)
        service_channels[i] -= 1  # уменьшаем время до окончания обслуживания

    for i in range(len(service_queue_waiting)):
        service_queue_waiting[i] -= 1

    for num in service_queue_waiting.copy():
        if num <= 0:
            service_queue_waiting.remove(num)
            service_queue.get()

    # Обновление отображения СМО
    for i in range(num_channels):
        if service_channels[i] > 0:
            channels[i].config(bg='green', text=f'Обслуживается\nОсталось: {service_channels[i]/3600:.2f} часов', font=("DejaVu Sans Mono", 12))
        else:
            channels[i].config(bg='red', text='Свободен', font=("DejaVu Sans Mono", 12))
    for i in range(queue_capacity):
        if i < service_queue.qsize():
            queue_labels[i].config(bg='blue', text=f'В очереди\nОжидание: {service_queue_waiting[i]/3600:.2f} часов', font=("DejaVu Sans Mono", 12))
        else:
            queue_labels[i].config(bg='white', text='')

    # Повторное обновление через 16 миллисекунд
    update_id = root.after(16, update_smo)

# Функция для запуска моделирования
def start_smo():
    global service_channels, service_queue, time, num_channels, queue_capacity, waiting_time_limit, arrival_rate, service_rate, channels, queue_labels, service_queue_waiting, next_arrival_time
    next_arrival_time = None

    # Получение параметров СМО из полей ввода
    num_channels = int(entry_n.get())
    queue_capacity = int(entry_m.get())
    waiting_time_limit = float(entry_t_ozh.get())
    arrival_rate = float(entry_λ.get())
    service_rate = float(entry_μ.get())

    # Инициализация СМО
    service_channels = [0]*num_channels
    service_queue = queue.Queue(maxsize=queue_capacity)
    service_queue_waiting = []

    # Инициализация времени
    time = 0

    # Создание метки для отображения каналов обслуживания
    service_channels_label = tk.Label(smo_frame, text="Service Channels:", font=("DejaVu Sans Mono", 12))
    service_channels_label.grid(row=0, column=0, columnspan=num_channels)

    # Создание отображения каналов обслуживания
    channels = []
    for i in range(num_channels):
        channel = tk.Label(smo_frame, width=20, height=10)
        channel.grid(row=1, column=i)  # Измените номер строки на 1
        channels.append(channel)

    # Создание метки для отображения очереди
    service_queue_label = tk.Label(smo_frame, text="Queue:", font=("DejaVu Sans Mono", 12))
    service_queue_label.grid(row=2, column=0, columnspan=num_channels)

    # Создание отображения очереди
    queue_labels = []
    for i in range(queue_capacity):
        q = tk.Label(smo_frame, width=20, height=10, font=("DejaVu Sans Mono", 12))
        q.grid(row=3, column=i)
        queue_labels.append(q)

    # Запуск обновления СМО
    update_id = root.after(16, update_smo)

# Функция для остановки моделирования
def stop_smo():
    global update_id, next_arrival_time
    next_arrival_time = None
    if update_id is not None:
        root.after_cancel(update_id)
        update_id = None

    # Очистка отображения СМО
    for channel in channels:
        channel.config(bg='white', text='', font=("DejaVu Sans Mono", 12))
    for q in queue_labels:
        q.config(bg='white', text='', font=("DejaVu Sans Mono", 12))

label_n = tk.Label(root, text="Количество каналов обслуживания (n):", font=("DejaVu Sans Mono", 15))
label_n.pack()
entry_n = tk.Entry(root, font=("DejaVu Sans Mono", 15))
entry_n.insert(0, "3")
entry_n.pack()

label_m = tk.Label(root, text="Длина очереди (m):", font=("DejaVu Sans Mono", 15))
label_m.pack()
entry_m = tk.Entry(root, font=("DejaVu Sans Mono", 15))
entry_m.insert(0, "4")
entry_m.pack()

label_λ = tk.Label(root, text="Интенсивность потока заявок [час^(-1)]:", font=("DejaVu Sans Mono", 15))
label_λ.pack()
entry_λ = tk.Entry(root, font=("DejaVu Sans Mono", 15))
entry_λ.insert(0, "10")
entry_λ.pack()

label_μ = tk.Label(root, text="Среднее время обслуживания запроса одним каналом (часов):", font=("DejaVu Sans Mono", 15))
label_μ.pack()
entry_μ = tk.Entry(root, font=("DejaVu Sans Mono", 15))
entry_μ.insert(0, "0.333333")
entry_μ.pack()

label_t_ozh = tk.Label(root, text="Среднее время ожидания в очереди (часов):", font=("DejaVu Sans Mono", 15))
label_t_ozh.pack()
entry_t_ozh = tk.Entry(root, font=("DejaVu Sans Mono", 15))
entry_t_ozh.insert(0, "0.166666")
entry_t_ozh.pack()

button_calculate = tk.Button(root, text="Вычислить", command=calculate_and_show, font=("DejaVu Sans Mono", 15))
button_calculate.pack()

start_button = tk.Button(root, text="Start", command=start_smo, font=("DejaVu Sans Mono", 15))  # Подпись на английском языке
start_button.pack()
stop_button = tk.Button(root, text="Stop", command=stop_smo, font=("DejaVu Sans Mono", 15))  # Подпись на английском языке
stop_button.pack()

root.mainloop()
