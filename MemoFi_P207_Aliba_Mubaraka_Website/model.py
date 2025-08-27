from model import load_and_predict
import os


old_mask_path = load_and_predict("benign (4).png")
# move the file to static/uploads
new_mask_path = os.path.join(os.path.dirname(__file__), 'static/uploads/predicted_mask.png')
os.rename(old_mask_path, new_mask_path)
# print the new path
print(new_mask_path)
# print the old path
print(old_mask_path)