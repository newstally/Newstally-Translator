# Third-party notices

NewsTally Translator is an independent integration wrapper. It is not developed,
endorsed, or maintained by AI4Bharat or the IndicTransToolkit maintainers.

## AI4Bharat IndicTrans2 checkpoints

The selected model checkpoints are published by AI4Bharat and are listed as
MIT-licensed in the upstream release documentation and individual model cards.
This project does **not** redistribute model weights; they are downloaded from
Hugging Face at runtime.

- `ai4bharat/indictrans2-en-indic-dist-200M`
- `ai4bharat/indictrans2-indic-en-dist-200M`
- `ai4bharat/indictrans2-indic-indic-dist-320M`

Upstream: <https://github.com/AI4Bharat/IndicTrans2>
License table: <https://github.com/AI4Bharat/IndicTrans2#license>

## IndicTransToolkit

The processor is provided by the separately maintained MIT-licensed package:
- <https://github.com/VarunGumma/IndicTransToolkit>
- <https://pypi.org/project/indictranstoolkit/>

Its source is not copied into this repository.

## Model paper

If you publish research or a technical report using IndicTrans2, cite:

```bibtex
@article{gala2023indictrans,
  title={IndicTrans2: Towards High-Quality and Accessible Machine Translation Models for all 22 Scheduled Indian Languages},
  author={Jay Gala and Pranjal A Chitale and A K Raghavan and Varun Gumma and Sumanth Doddapaneni and Aswanth Kumar M and Janki Atul Nawale and Anupama Sujatha and Ratish Puduppully and Vivek Raghavan and Pratyush Kumar and Mitesh M Khapra and Raj Dabre and Anoop Kunchukuttan},
  journal={Transactions on Machine Learning Research},
  year={2023},
  url={https://openreview.net/forum?id=vfT4YuzAYA}
}
```
