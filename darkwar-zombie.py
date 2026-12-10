import os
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
# 3. ลอจิกการทำงานหลัก (ตีซอมบี้)
# ==========================================
def attack_zombie_routine():
    print("======================== เริ่มลูปค้นหาและโจมตีซอมบี้ =================================")
    
    # 1. กดปุ่มค้นหา/เรดาร์
    if find_and_click('images/zoom.png'):
        # 2. กดปุ่มรวมพล (Join)
        if find_and_click('images/join.png'):
            # 2. เลือกแท็บซอมบี้
            if find_and_click('images/sumo_icon.png'):
                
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
        print(f"[+] ตั้งเป้าส่งทัพ {max_attack_count} ครั้ง | พักรอทัพกลับมา {return_wait_seconds} วินาที")
        
        is_attack: bool = True
        success_count: int = 0
        energy_refill_count: int = 0
        
        while is_attack:
            if find("images/frank.png"):
                print("[+] พบ Frank ปิดโปรแกรมก่อนนะจ๊ะ เดี๋ยวบิน!!! ")
                is_attack = False
                break
            success = attack_zombie_routine()
            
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