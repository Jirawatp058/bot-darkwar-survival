import os
import re
import pyautogui
import time
import cv2
import numpy as np
from pywinauto import Desktop

# ==========================================
# 1. ระบบจัดการหน้าต่างเกม (ล็อคขนาด/ตำแหน่ง)
# ==========================================
def setup_game_window(window_title):
    print(f"[*] กำลังค้นหาหน้าต่างโปรแกรม: '{window_title}' ...")
    try:
        # 💡 แก้ไขตรงนี้: เปลี่ยนจาก backend="uia" เป็น backend="win32"
        windows = Desktop(backend="win32").windows(title_re=f".*{window_title}.*", visible_only=True)
        
        if not windows:
            print(f"[-] หาหน้าต่าง '{window_title}' ไม่เจอ โปรดเปิดเกมก่อนครับ")
            return False
            
        app_window = windows[0]
        app_window.set_focus()
        time.sleep(1) 
        
        # ตอนนี้จะสามารถใช้ move_window ได้แล้วครับ
        app_window.move_window(x=0, y=0, width=850, height=950)
        print("[+] ล็อคขนาดและตำแหน่งหน้าต่างเกมเรียบร้อย!")
        return True
    except Exception as e:
        print(f"[!] เกิดข้อผิดพลาดตอนจัดการหน้าต่าง: {e}")
        return False

# ==========================================
# 2. ฟังก์ชันช่วยเหลือ (หาพื้นที่, หาปุ่ม, คลิก)
# ==========================================
def click_safe_ground():
    print("[?] กำลังสแกนหาพื้นที่ว่างๆ (หลบหลีกสิ่งปลูกสร้าง)...")
    try:
        # จับภาพเฉพาะบริเวณหน้าต่างเกม (0, 0, 850, 950) เพื่อไม่ให้คลิกหลุดออกนอกจอเกม
        screen = pyautogui.screenshot(region=(0, 0, 850, 950))
        screen_np = np.array(screen)
        frame_bgr = cv2.cvtColor(screen_np, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)

        # ช่วงสีของพื้นหญ้าสีเขียวในเกม (Hue: 28-55, Sat: 80-140, Val: 100-160)
        # คุมค่า Sat/Val ไม่ให้สูงหรือต่ำเกินไป เพื่อหลบเงาอาคาร, แสงไฟ/ลำแสงสีเขียว และไอคอนใบโคลเวอร์
        lower_ground = np.array([28, 80, 100])
        upper_ground = np.array([55, 140, 160])
        mask = cv2.inRange(hsv, lower_ground, upper_ground)

        # ตัด UI ขอบหน้าต่างเกมออก เพื่อไม่ให้คลิกโดนปุ่ม UI หรือแถบประกาศ
        mask[:150, :] = 0    # แถบไตเติลบาร์ + UI ด้านบน + แถบประกาศ
        mask[-110:, :] = 0   # แถบ UI ด้านล่าง (ฮีโร่ / แชท / ที่หลบภัย)
        mask[:, :110] = 0    # ไอคอน UI ด้านซ้าย
        mask[:, -110:] = 0   # ไอคอน UI ด้านขวา

        # ใช้ erode กัดขอบ mask ออก เว้นระยะห่างจากสิ่งปลูกสร้างและเส้นขอบอาณาเขต
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        mask = cv2.erode(mask, kernel, iterations=1)

        # ใช้ distanceTransform เพื่อหาจุดลึกที่สุดในพื้นที่ว่าง
        # (คือจุดที่ห่างจากเส้นขอบของสิ่งปลูกสร้าง/เงาดำ/UI หน้าจอ มากที่สุด)
        dist_transform = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(dist_transform)

        # max_val คือระยะรัศมี(พิกเซล) จากจุดศูนย์กลางถึงขอบสิ่งกีดขวางที่ใกล้ที่สุด
        # กำหนดรัศมีขั้นต่ำ 20 พิกเซล (พื้นที่ว่างต้องกว้างอย่างน้อย ~40x40 พิกเซล)
        if max_val >= 20:
            center_x, center_y = max_loc
            pyautogui.click(center_x, center_y)
            print(f"[+] เจอพื้นที่ปลอดภัยกว้างพอ (รัศมี {int(max_val)} px) คลิกหลบสิ่งเจือปนที่ (X:{center_x}, Y:{center_y})")
            time.sleep(1)
            return True
        else:
            print(f"[-] พื้นที่ว่างแคบเกินไป เสี่ยงคลิกโดนบ้านอื่น (หาระยะได้แค่ {int(max_val)} px)")
            return False
            
    except Exception as e:
        print(f"[!] เกิดข้อผิดพลาดใน click_safe_ground: {e}")
        return False

def find_and_click(image_path, confidence=0.8, wait_time=2):
    try:
        location = pyautogui.locateCenterOnScreen(image_path, confidence=confidence)
        if location:
            pyautogui.moveTo(location)
            pyautogui.click()
            # print(f"[+] คลิกสำเร็จ: {image_path}")
            time.sleep(wait_time) 
            return True
        else:
            print(f"[-] หาไม่เจอ: {image_path}")
            return False
    except Exception as e:
        return False

def click(image_path, confidence=0.8, wait_time=2):
    try:
        location = pyautogui.locateCenterOnScreen(image_path, confidence=confidence)
        if location:
            pyautogui.moveTo(location)
            pyautogui.click()
            time.sleep(wait_time) 
            return True
        else:
            return False
    except Exception as e:
        return False

def find(image_path, confidence=0.8, wait_time=1.25):
    try:
        location = pyautogui.locateCenterOnScreen(image_path, confidence=confidence)
        if location:
            # print(f"[+] หาเจอ: {image_path}")
            time.sleep(wait_time) 
            return True
        else:
            return False
    except Exception as e:
        return False

def add_energy():
    print("======================== เริ่มลูปเติมพลังงาน ================================")
    click('images/energy20.png', wait_time=0.2)
    return True

def wait_with_countdown(seconds: int, label: str = "พักรอทัพกลับมา") -> None:
    if seconds <= 0:
        return
    print(f"{label} {seconds} วินาที...", flush=True)
    launcher_mode = os.environ.get("BOT_LAUNCHER_MODE") == "1"
    for remaining in range(seconds, 0, -1):
        mins, secs = divmod(remaining, 60)
        if launcher_mode:
            print(f"[COUNTDOWN]|{label}|{remaining}|{seconds}", flush=True)
        else:
            print(f"\r[*] {label}: เหลือ {mins:02d}:{secs:02d} ({remaining} วินาที)   ", end="", flush=True)
        time.sleep(1)
    if launcher_mode:
        print("[COUNTDOWN_DONE]", flush=True)
        print(f"[+] {label} ครบเวลาแล้ว!", flush=True)
    else:
        print(f"\r[+] {label} ครบเวลาแล้ว!                                 ", flush=True)

# ==========================================
# 2.5 ระบบปรับเลเวลซอมบี้ (ลากแถบ + อ่าน Lv. ด้วย RapidOCR)
# ==========================================
_OCR_ENGINE = None

def get_ocr_engine():
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR
        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE

def _match_multiscale_gray(region_gray, template_path, scales=(0.75, 0.80, 0.85, 0.90, 0.95, 1.0), threshold=0.72):
    tpl = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)
    if tpl is None:
        return None
    rh, rw = region_gray.shape[:2]
    best_score = -1.0
    best_box = None
    for scale in scales:
        tw, th = int(tpl.shape[1] * scale), int(tpl.shape[0] * scale)
        if tw < 8 or th < 8 or tw > rw or th > rh:
            continue
        tpl_scaled = cv2.resize(tpl, (tw, th), interpolation=cv2.INTER_AREA)
        res = cv2.matchTemplate(region_gray, tpl_scaled, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val > best_score:
            best_score = max_val
            best_box = (max_loc[0], max_loc[1], tw, th)
    if best_score >= threshold and best_box is not None:
        return best_box
    return None

def find_slider_controls(window_region=(0, 0, 850, 950)):
    """ค้นหาตำแหน่งปุ่ม [-], [+], แถบเลื่อน และแถบตัวเลข Lv.XX ในหน้าต่างค้นหาซอมบี้"""
    screen = pyautogui.screenshot(region=window_region)
    frame_bgr = cv2.cvtColor(np.array(screen), cv2.COLOR_RGB2BGR)
    frame_gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)

    find_tpl = cv2.imread('images/find.png')
    if find_tpl is None:
        return None
    res = cv2.matchTemplate(frame_bgr, find_tpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(res)
    if max_val < 0.75:
        return None

    fx, fy = max_loc
    fh, fw = find_tpl.shape[:2]
    fcy = fy + fh // 2

    # ตัดเฉพาะแถบแนวนอนระดับเดียวกับปุ่ม "ค้นหา" (ด้านซ้ายของปุ่มค้นหา)
    band_y0 = max(0, fcy - 35)
    band_y1 = min(frame_gray.shape[0], fcy + 35)
    band_x1 = max(1, fx)
    band_gray = frame_gray[band_y0:band_y1, 0:band_x1]

    mid_x = band_x1 // 2
    minus_local = _match_multiscale_gray(band_gray[:, :mid_x], 'images/minus_btn.png')
    plus_local = _match_multiscale_gray(band_gray[:, mid_x:], 'images/plus_btn.png')
    if minus_local is None or plus_local is None:
        return None

    mx, my, mw, mh = minus_local
    px, py, pw, ph = plus_local
    px += mid_x

    ox, oy = window_region[0], window_region[1]
    minus_left = ox + mx
    minus_right = ox + mx + mw
    minus_center = (ox + mx + mw // 2, oy + band_y0 + my + mh // 2)

    plus_left = ox + px
    plus_right = ox + px + pw
    plus_center = (ox + px + pw // 2, oy + band_y0 + py + ph // 2)

    track_y = (minus_center[1] + plus_center[1]) // 2
    track_left = minus_right + 14
    track_right = plus_left - 16

    lv_x0 = max(ox, minus_left)
    lv_x1 = min(ox + window_region[2], plus_right + 12)
    lv_y0 = max(oy, track_y - 44)
    lv_h = 26
    lv_region = (lv_x0, lv_y0, max(10, lv_x1 - lv_x0), lv_h)

    return {
        "minus_center": minus_center,
        "plus_center": plus_center,
        "track_left": track_left,
        "track_right": track_right,
        "track_y": track_y,
        "lv_region": lv_region,
    }

def _parse_level_from_ocr(ocr_result, lv_x0, track_left, track_right, scale=2.0, pad=24):
    if not ocr_result:
        return None, None

    candidates = []
    for item in ocr_result:
        box, text, score = item[0], str(item[1]), float(item[2])
        cleaned = text.strip()
        # 1. จับรูปแบบ Lv.XX ก่อน (แม่นยำสุด)
        m = re.search(r"lv\.?\s*([0-9oOlI]{1,3})", cleaned, flags=re.IGNORECASE)
        priority = 2
        if not m:
            # 2. สำรอง: ตัวเลขล้วน 1-2 หลัก
            m = re.search(r"\b(\d{1,2})\b", cleaned)
            priority = 1
        if not m:
            continue
        digits = (
            m.group(1)
            .replace("O", "0")
            .replace("o", "0")
            .replace("l", "1")
            .replace("I", "1")
        )
        if not digits.isdigit():
            continue
        val = int(digits)
        if 1 <= val <= 99:
            box_cx = sum(pt[0] for pt in box) / 4.0
            local_x = (box_cx - pad) / scale
            thumb_x = int(max(track_left, min(track_right, lv_x0 + local_x)))
            candidates.append((priority, score, val, thumb_x))

    if not candidates:
        return None, None
    candidates.sort(key=lambda c: (c[0], c[1]), reverse=True)
    _, _, best_val, best_thumb_x = candidates[0]
    return best_val, best_thumb_x

def read_slider_level(controls):
    """อ่านค่า Lv.XX ปัจจุบันเหนือแถบเลื่อนด้วย RapidOCR"""
    lv_region = controls["lv_region"]
    strip = pyautogui.screenshot(region=lv_region)
    strip_bgr = cv2.cvtColor(np.array(strip), cv2.COLOR_RGB2BGR)

    scale = 2.0
    pad = 24
    upscaled = cv2.resize(strip_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    padded = cv2.copyMakeBorder(upscaled, pad, pad, pad, pad, cv2.BORDER_REPLICATE)

    ocr = get_ocr_engine()
    result, _ = ocr(padded)
    return _parse_level_from_ocr(
        result,
        lv_x0=lv_region[0],
        track_left=controls["track_left"],
        track_right=controls["track_right"],
        scale=scale,
        pad=pad,
    )

def select_zombie_level(target_level: int, min_level: int = 1, max_level: int = 35) -> bool:
    """ลากแถบและปรับเลเวลซอมบี้ด้วย RapidOCR + ปุ่ม [+]/[-] ให้ตรงตามเป้าหมาย"""
    if target_level <= 0:
        return True

    print(f"[*] กำลังปรับเลเวลซอมบี้เป็น Lv.{target_level} (ลากแถบ + OCR)...")
    try:
        controls = find_slider_controls()
        if not controls:
            print("[-] ไม่พบแถบปรับเลเวลซอมบี้ ข้ามไปกดค้นหาตามค่าเดิม")
            return False

        current, thumb_x = read_slider_level(controls)
        if current is not None:
            print(f"[*] OCR อ่านเลเวลปัจจุบันได้: Lv.{current}")
        else:
            print("[-] OCR อ่านเลเวลเริ่มต้นไม่ได้ กำลังลากแถบตามสัดส่วน...")

        if current == target_level:
            print(f"[+] เลเวลซอมบี้อยู่ที่ Lv.{current} ตรงตามเป้าหมายแล้ว!")
            return True

        track_left = controls["track_left"]
        track_right = controls["track_right"]
        track_y = controls["track_y"]

        # ขั้นที่ 1: ลากแถบไปยังตำแหน่งเป้าหมาย (เมื่อห่างตั้งแต่ 3 เลเวลขึ้นไป หรืออ่านค่าเริ่มต้นไม่ได้)
        if current is None or abs(target_level - current) >= 3:
            ratio = (target_level - min_level) / max(1, (max_level - min_level))
            ratio = max(0.0, min(1.0, ratio))
            target_x = int(track_left + ratio * (track_right - track_left))

            if thumb_x is not None:
                print(f"[*] ลากแถบเลเวลจาก X:{thumb_x} -> X:{target_x}")
                pyautogui.moveTo(thumb_x, track_y)
                pyautogui.mouseDown()
                pyautogui.moveTo(target_x, track_y, duration=0.25)
                pyautogui.mouseUp()
            else:
                print(f"[*] คลิกแถบเลเวลที่ X:{target_x}")
                pyautogui.click(target_x, track_y)

            time.sleep(0.25)
            current, thumb_x = read_slider_level(controls)
            if current is not None:
                print(f"[*] หลังลากแถบ OCR อ่านได้: Lv.{current}")

        if current is None:
            print("[-] OCR อ่านค่าเลเวลหลังลากไม่สำเร็จ ดำเนินการค้นหาต่อด้วยตำแหน่งปัจจุบัน")
            return False

        # ขั้นที่ 2: ปรับละเอียดด้วยปุ่ม [+] / [-] และยืนยันด้วย OCR จนตรงเป้าหมาย
        for _ in range(10):
            if current == target_level:
                break
            diff = target_level - current
            btn = controls["plus_center"] if diff > 0 else controls["minus_center"]
            direction = "+" if diff > 0 else "-"
            steps = min(abs(diff), 15)
            print(f"[*] ปรับละเอียด: กด [{direction}] {steps} ครั้ง (Lv.{current} -> Lv.{target_level})")
            for _ in range(steps):
                pyautogui.click(btn[0], btn[1])
                time.sleep(0.06)
            time.sleep(0.2)

            new_level, _ = read_slider_level(controls)
            if new_level is None:
                print("[-] OCR อ่านค่าหลังปรับละเอียดไม่สำเร็จ")
                break
            if new_level == current:
                print(f"[!] แถบเลเวลอยู่ที่ขีดจำกัด (Lv.{current}) แล้ว ใช้เลเวลนี้ในการค้นหา")
                break
            current = new_level

        print(f"[+] ตั้งเลเวลซอมบี้เป็น Lv.{current} เรียบร้อยแล้ว!")
        return current == target_level
    except Exception as e:
        print(f"[!] เกิดข้อผิดพลาดขณะปรับเลเวลซอมบี้: {e}")
        return False

# ==========================================
# 3. ลอจิกการทำงานหลัก (ตีซอมบี้)
# ==========================================
def attack_zombie_routine(target_level: int = 0):
    print("======================== เริ่มลูปค้นหาและโจมตีซอมบี้ =================================")
    
    # 1. กดปุ่มค้นหา/เรดาร์
    if find_and_click('images/zoom.png'):
        # 2. กดปุ่มรวมพล (Join)
        if find_and_click('images/join.png') or find_and_click('images/joininactive.png'):
            # 2. เลือกแท็บซอมบี้
            if find_and_click('images/sumo_icon.png'):
                # 2.5 ปรับเลเวลซอมบี้ตามที่ตั้งไว้ (ลากแถบ + OCR)
                if target_level > 0:
                    select_zombie_level(target_level)

                # 3. กดยืนยันค้นหา 
                if find_and_click('images/find.png', wait_time=3):
                    print("[+] พบซอมบี้")
                    
                    # 4. กดโจมตีซอมบี้บนแผนที่
                    if find_and_click('images/rally.png'):
                        print("[+] กดรวมพล")
                        
                        # 5. เช็คว่าพลังศัตรูตีไหวไหม
                        if find('images/good_enermy.png') or find('images/same_enermy.png') or find('images/warning_enermy.png'):
                            print("[+] ศัตรูพลังน้อยกว่า")
                            
                            # 6. กดปุ่มเตรียมส่งทัพ
                            if find_and_click('images/start-rally.png'):
                                
                                # เช็คว่ามีคนตีไปแล้วหรือยัง
                                if find_and_click('images/cancle.png'):
                                    print("[-] ตีซอมบี้ซ้ำคนอื่น ยกเลิก!")
                                    return False
                                else:
                                    current_time = time.strftime("%H:%M:%S", time.localtime())
                                    print(f">>> ส่งทัพสำเร็จ! เวลา: {current_time} <<<")
                                    return True
                        else:
                            # print("[-] ศัตรูพลังเยอะกว่า (หรือหา good_enermy ไม่เจอ)")
                            return False
                        
    print("=== ลูปโจมตีล้มเหลว หรือ ไม่พบเป้าหมาย ===")
    return False


    

# ==========================================
# 4. ลูปควบคุมบอท
# ==========================================
if __name__ == "__main__":
    def main():
        GAME_NAME = "DarkWar" # ชื่อหน้าต่างเกม
        
        print("*********************** โปรแกรมจะเริ่มทำงานใน 5 วินาที... *************************")
        time.sleep(5)
        
        # บังคับล็อคหน้าต่างก่อนเริ่มบอทเสมอ
        setup_game_window(GAME_NAME)
        
        max_attack_count = int(input("[?] ต้องการส่งทัพกี่ครั้ง? : "))
        raw_wait = os.environ.get("RETURN_WAIT_SECONDS", "130").strip()
        return_wait_seconds = int(raw_wait) if raw_wait.isdigit() else 130
        raw_level = os.environ.get("TARGET_ZOMBIE_LEVEL", "0").strip()
        target_zombie_level = int(raw_level) if raw_level.isdigit() else 0
        level_text = f"Lv.{target_zombie_level}" if target_zombie_level > 0 else "ไม่ปรับ (ใช้ค่าเดิม)"
        print(f"[+] ตั้งเป้าส่งทัพ {max_attack_count} ครั้ง | พักรอทัพกลับมา {return_wait_seconds} วินาที | เลเวลซอมบี้: {level_text}")
        
        is_attack: bool = True
        success_count: int = 0
        energy_refill_count: int = 0
        
        while is_attack:
            if find("images/frank.png"):
                print("[+] พบ Frank ปิดโปรแกรมก่อนนะจ๊ะ เดี๋ยวบิน!!! ")
                is_attack = False
                break
            success = attack_zombie_routine(target_level=target_zombie_level)
            
            if success:
                success_count += 1  # type: ignore
                print(f">>> ส่งทัพสำเร็จไปแล้ว {success_count}/{max_attack_count} ครั้ง <<<")
                print(f">>> เติมพลังงานไปแล้ว {energy_refill_count} ครั้ง <<<")
                
                if success_count >= max_attack_count:
                    print(f"[✔] ส่งทัพครบ {max_attack_count} ครั้งแล้ว หยุดการทำงาน!")
                    is_attack = False
                    break
                
                wait_with_countdown(return_wait_seconds, "พักรอทัพกลับมา")
                
            else:
                # วิเคราะห์สาเหตุที่ล้มเหลวและแก้ไขสถานการณ์
                if find_and_click('images/back.png'): 
                    print("[+] ออกจากหน้าต่าง ลองใหม่ใน 2 วินาที...")
                    time.sleep(2)
                elif find_and_click("images/world.png"):
                    print("[+] อยู่ในบ้าน (กดออกแผนที่โลก) ลองใหม่ใน 3 วินาที...")
                    time.sleep(3)
                elif find_and_click("images/add-energy.png"):
                    add_energy()
                    energy_refill_count += 1  # type: ignore
                    time.sleep(3)
                elif find("images/trucknotavailable.png"):
                    click_safe_ground()
                    print("[-] รถไม่ว่าง ลองใหม่ใน 60 วินาที...")
                    time.sleep(60)
                elif not find("images/good_enermy.png"): # ปรับ logic เช็ครูปให้เขียนสั้นลง
                    click_safe_ground()
                    print("[-] ศัตรูพลังเยอะกว่า (หรือหาปุ่มไม่เจอ) ลองใหม่ใน 30 วินาที...")
                    time.sleep(30)
                else:
                    click_safe_ground()
                    print("[-] ปัญหาอื่นๆ เคลียร์หน้าจอแล้วลองใหม่ใน 3 วินาที...")
                    time.sleep(3)

    main()