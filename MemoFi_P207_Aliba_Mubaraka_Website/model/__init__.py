import torch, matplotlib
from torchvision import transforms
from PIL import Image
import os
import matplotlib.pyplot as plt
matplotlib.use('Agg')
model_path = 'unet_model.pth'
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

from torch.utils.data import Dataset
from torchvision import transforms
from PIL import Image
import numpy as np

class CustomImageMaskDataset(Dataset):
    np.random.seed(42)
    torch.manual_seed(42)
    def __init__(self, dataframe, image_transform=None):
        self.data = dataframe
        self.image_transform = image_transform

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        image_path = self.data.iloc[idx]['image_path']
        mask_path = self.data.iloc[idx]['mask_path']

        image = Image.open(image_path).convert('L')
        mask = Image.open(mask_path).convert('L')

        if self.image_transform:
            image = self.image_transform(image)
            mask = self.image_transform(mask)

        return image, mask

import torch.nn as nn
class ConvBlock(nn.Module):
    def __init__(self, input_channel, out_channel, dropout):
        super(ConvBlock, self).__init__()
        self.conv2d_1 = nn.Conv2d(input_channel, out_channel, kernel_size=3, padding=1)
        self.batchnorm_1 = nn.BatchNorm2d(out_channel)
        self.relu_1 = nn.ReLU()

        self.dropout = nn.Dropout(dropout)

        self.conv2d_2 = nn.Conv2d(out_channel, out_channel, kernel_size=3, padding=1)
        self.batchnorm_2 = nn.BatchNorm2d(out_channel)
        self.relu_2 = nn.ReLU()

    def forward(self, x):
        x = self.conv2d_1(x)
        x = self.batchnorm_1(x)
        x = self.relu_1(x)

        x = self.dropout(x)

        x = self.conv2d_2(x)
        x = self.batchnorm_2(x)
        x = self.relu_2(x)

        return x

class Encoder(nn.Module):
    def __init__(self, input_channel, out_channel, dropout):
        super(Encoder, self).__init__()
        self.conv2d_1 = ConvBlock(input_channel, out_channel, dropout)
        self.maxpool = nn.MaxPool2d((2,2))
        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        x = self.conv2d_1(x)
        p = self.maxpool(x)
        p = self.dropout(p)

        return x, p

class Decoder(nn.Module):
    def __init__(self, input_channel, output_channel, dropout):
        super(Decoder, self).__init__()
        self.conv_t = nn.ConvTranspose2d(input_channel, output_channel, stride=2, kernel_size=2)
        self.conv2d_1 = ConvBlock(output_channel*2, output_channel, dropout)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x, skip):
        x = self.conv_t(x)
        x = torch.cat([x, skip], dim=1)
        x = self.dropout(x)
        x = self.conv2d_1(x)

        return x

class Unet(nn.Module):

    def __init__(self, input_channel=1):
        super().__init__()
        self.encoder_1 = Encoder(input_channel, 64, 0.07)
        self.encoder_2 = Encoder(64, 128, 0.08)
        self.encoder_3 = Encoder(128, 256, 0.09)
        self.encoder_4 = Encoder(256, 512, 0.1)

        self.conv_block = ConvBlock(512, 1024, 0.11)

        self.decoder_1 = Decoder(1024, 512, 0.1)
        self.decoder_2 = Decoder(512, 256, 0.09)
        self.decoder_3 = Decoder(256, 128, 0.08)
        self.decoder_4 = Decoder(128, 64, 0.07)

        self.cls = nn.Conv2d(64, 1, kernel_size=1, padding=0)
        self.relu = nn.Sigmoid()

    def forward(self, x):

        """ ------ Encoder ------"""
        x1, p1 = self.encoder_1(x)
        x2, p2 = self.encoder_2(p1)
        x3, p3 = self.encoder_3(p2)
        x4, p4 = self.encoder_4(p3)

        """ ------ BottleNeck ------"""
        x5 = self.conv_block(p4)

        """ ------ Decoder ------"""
        x6 = self.decoder_1(x5, x4)
        x7 = self.decoder_2(x6, x3)
        x8 = self.decoder_3(x7, x2)
        x9 = self.decoder_4(x8, x1)

        """ ------ Final Layer ------"""
        x_final = self.cls(x9)
        x_final = self.relu(x_final)

        return x_final

# Load model
model = Unet(1).to(device)
model.load_state_dict(torch.load(model_path, map_location=device))
model.eval()

# pip install matplotlib==3.7.2 numpy==1.25.0 opencv_contrib_python==4.8.1.78 opencv_python==4.8.0.76 pandas==2.0.3 Pillow==10.1.0 scikit_learn==1.3.2 torch==2.0.1 torchvision==0.15.2

def load_and_predict(image_path, classification_confidence, predicted_class):
    img = Image.open(image_path).convert('RGB')
    image_size = 256

    transform = transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.Grayscale(),
        transforms.ToTensor()
    ])

    input_tensor = transform(img).unsqueeze(0).to(device)

    # Predict
    with torch.no_grad():
        output = model(input_tensor)
        output = torch.sigmoid(output)
        pred_mask = output.squeeze().cpu().numpy()

    # Calculate masking confidence
    masking_confidence = float(np.mean(pred_mask))

    # Plot Input and Predicted Mask
    fig, axs = plt.subplots(1, 2, figsize=(10, 5))
    fig.suptitle(f"Predicted Class: {predicted_class}", fontsize=16, fontweight='bold')


    axs[0].imshow(img, cmap='gray')
    axs[0].set_title("Input Image")
    axs[0].axis("off")

    axs[1].imshow(pred_mask, cmap='gray')
    axs[1].set_title("Predicted Mask")
    axs[1].axis("off")

    # Add confidence text to the figure
    plt.figtext(0.5, 0.01,
                f"Classification Confidence: {(classification_confidence / 100):.2%} | "
                f"Masking Confidence: {masking_confidence:.2%}",
                ha="center", fontsize=14)

    plt.tight_layout(rect=[0, 0.03, 1, 1])

    # Save visualization
    path = os.path.dirname(__file__) + '/predicted_mask.png'
    plt.savefig(path)
    plt.close()

    return path, masking_confidence

