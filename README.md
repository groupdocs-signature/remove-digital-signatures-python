# Removing Digital Signatures from Documents in Python

[![Product Page](https://img.shields.io/badge/Product%20Page-2865E0?style=for-the-badge&logo=appveyor&logoColor=white)](https://products.groupdocs.com/signature/python-net/)
[![Docs](https://img.shields.io/badge/Docs-2865E0?style=for-the-badge&logo=Hugo&logoColor=white)](https://docs.groupdocs.com/signature/python-net/)
[![Blog](https://img.shields.io/badge/Blog-2865E0?style=for-the-badge&logo=WordPress&logoColor=white)](https://blog.groupdocs.com/categories/groupdocs.signature-product-family/)
[![Free Support](https://img.shields.io/badge/Free%20Support-2865E0?style=for-the-badge&logo=Discourse&logoColor=white)](https://forum.groupdocs.com/c/signature/13)
[![Temporary License](https://img.shields.io/badge/Temporary%20License-2865E0?style=for-the-badge&logo=rocket&logoColor=white)](https://purchase.groupdocs.com/temp-license/100124)

## Overview

`remove-digital-signatures-python` is a runnable Python demo that reads the digital signatures of a
document and takes them off again with GroupDocs.Signature for Python via .NET: list who signed and
when, withdraw one signer from a PDF while the other signature stays, clear a fully signed PDF so it
can be revised, and reset a signed Word approval. It runs against a two-signer service agreement and
a signed DOCX; the names, numbers and addresses are fictional and the certificates are self-signed
demo certificates.

## Technology Stack

- **Platform**: Python via .NET, CPython 3.5-3.14 (run here on 3.13)
- **Product**: GroupDocs.Signature for Python via .NET 26.12.0
- **Language**: Python
- **Document formats**: PDF and DOCX in this sample; the delete API covers the formats listed in the
  product documentation

## Problem Statement

A signed document is finished, which is exactly the problem when it is not. A counterparty signs
with the wrong entity name and has to sign again. A clause changes after both parties have signed.
An approval form is signed and then the amount on it is corrected. In all three cases the document
has to become editable again, and the signature that no longer applies has to come off.

The removal itself is one call. Everything around it is where the work is. You have to know who
signed before you can decide whose signature leaves, and the signer's name lives in the
certificate, not in the document body. Removing one signature out of two is not the same operation
as clearing all of them, and what is supported differs by format. And nothing in the result tells
you whether what you got back is what you wanted - only a second read of the written file does.

## Solution Overview

GroupDocs.Signature for Python via .NET exposes the search and the delete through one `Signature`
object, so the sequence is read, decide, delete, read again. Key technical points:

- **`DigitalSearchOptions`** - returns `DigitalSignature` objects carrying `certificate`,
  `sign_time` and `is_valid`.
- **`subject_name` filter** - narrows the search to certificates whose subject contains the given
  text, case ignored, so a signer can be addressed by name.
- **`delete(signature)`** - removes one found signature and returns a bool.
- **`delete(list)`** - removes several and returns a `DeleteResult` with `succeeded` and `failed`.
- **`delete(SignatureType.DIGITAL)`** - removes without a search first; the documentation
  recommends it for formats other than PDF, where signatures come off all at once.

`delete()` saves into the document that is open and takes no output path, so every method that
deletes copies the source to the output path first and opens the copy.

## Prerequisites

Before running these examples, ensure you have:

- **Python** - 3.5 to 3.14, with pip; this sample was run on 3.13
- **Package** - `groupdocs-signature-net` 26.12.0, the only line in `requirements.txt`
- **Documents** - files that already carry digital signatures; the two in `documents/` are signed
  with self-signed demo certificates
- **Licence** - optional; in evaluation mode the library accepts documents of up to 2 pages

## Getting Started

### Installation

**Using Package Manager:**

```bash
pip install -r requirements.txt
```

**Manual Installation:**

`pip install groupdocs-signature-net==26.12.0` installs the same version. The package bundles the
.NET runtime. Windows and macOS need nothing more; on Linux, install ICU and fontconfig as the
[system requirements](https://docs.groupdocs.com/signature/python-net/system-requirements/)
describe.

### Configuration

1. Put the two signed documents in `documents/` (they are in the repository).
2. Set `license_path` in `apply_license()` to your `.lic` file, or leave the placeholder in place
   and run in evaluation mode.
3. Run `python remove_digital_signatures_demo.py`; results are written to `Result/`.

## Repository Structure

```
remove-digital-signatures-python/
|
├── remove_digital_signatures_demo.py          four methods plus main()
├── requirements.txt                           groupdocs-signature-net 26.12.0
├── LICENSE                                    MIT License
├── .gitignore                                 keeps Result/ and *.lic out of git
├── .gitattributes                             PDFs and Office files as binary
└── documents/
    ├── service-agreement-signed.pdf           two signers, one signature each
    └── purchase-approval-signed.docx          one signature
```

### File Descriptions

- **remove_digital_signatures_demo.py** - the whole demo: the listing method, the per-signer
  withdrawal, the full clear for PDF, the Word reset, and a `main()` that checks every count it
  prints.
- **requirements.txt** - pins the package version the output below was produced with.
- **documents/** - the inputs; `Result/` is created by the run and gitignored.

## Code Implementation

### Implementation: list every signature before deciding

Nothing should be removed before you know what is there. The search returns one `DigitalSignature`
per signature, and the signer's name is read from the certificate subject.

```python
with Signature(path) as signature:
    found = signature.search([DigitalSearchOptions()]).signatures
    print(f"{os.path.basename(path)}: {len(found)} digital signature(s)")
    for digital in found:
        print(f"  {digital.certificate.subject}, "
              f"signed {digital.sign_time:%Y-%m-%d %H:%M}, valid: {digital.is_valid}")
    return len(found)
```

#### Technical Details

`sign_time` is the signing moment stored in the document, and `is_valid` says whether
GroupDocs.Signature finds the signature valid for the document as it stands - it is not a verdict
on whether the certificate is trustworthy. The self-signed demo certificates in this repository
report `valid: True` for that reason.

**Key Components:**
- `DigitalSearchOptions`: the unfiltered digital search
- `digital.certificate.subject`: the signer, as written in the certificate
- `digital.is_valid`: signature still matches the document

**Output:** `service-agreement-signed.pdf: 2 digital signature(s)`, then `CN=Mira Kovalen, signed
2026-12-17 18:33, valid: True` and `CN=Riley Hart, signed 2026-12-17 18:34, valid: True`.

---

### Implementation: withdraw one signer, keep the other

The client has to sign again; the provider's signature stays. The signer is addressed by the text
of the certificate subject.

```python
options = DigitalSearchOptions()
options.subject_name = subject_name
found = signature.search([options]).signatures
if not found:
    print(f"Agreement: no signature by {subject_name} found")
    return False

signer_signature = found[0]
subject = signer_signature.certificate.subject
removed = signature.delete(signer_signature)
```

#### Technical Details

`subject_name` matches as a substring with case ignored, so `"CN=Riley Hart"` and `"riley hart"`
both find the same signature. The empty result is handled as a normal outcome, not an error - an
agreement whose signature was already withdrawn returns nothing. Per the documentation, removing
one signature out of several is supported for PDF documents, which is why this method is the PDF
one and the Word reset below takes a different route.

**Key Components:**
- `options.subject_name`: the signer filter
- `signature.delete(signer_signature)`: single-signature delete, returns a bool

**Parameters:**
- `subject_name`: text contained in the certificate subject, for example `CN=Riley Hart`

**Output:** `Agreement: signature of CN=Riley Hart removed: True`, and the verification read finds
`CN=Mira Kovalen` alone in the written file.

---

### Implementation: clear a fully signed PDF for a new round

The agreement is being revised, so every signature goes and the document becomes editable again.

```python
to_remove = signature.search([DigitalSearchOptions()]).signatures
result = signature.delete(to_remove)
print(f"Agreement: {len(result.succeeded)} signature(s) removed, "
      f"{len(result.failed)} failed -> {output_path}")
```

#### Technical Details

The search collects both signers and the whole list goes to one `delete()` call. A list delete
returns a `DeleteResult`, and both of its lists matter: reading `succeeded` alone turns a partial
removal into a silent pass. An empty `failed` is not by itself proof that the document is clean -
the verification search is.

**Key Components:**
- `DeleteResult.succeeded` / `.failed`: removed signatures and the ones that stayed
- the visible signature boxes leave the page together with the signatures

**Output:** `Agreement: 2 signature(s) removed, 0 failed`, and the written file reports
`0 digital signature(s)`.

---

### Implementation: reset a signed Word approval

The purchase approval has to be revised and approved again, and DOCX is not PDF.

```python
result = signature.delete(SignatureType.DIGITAL)
print(f"Approval: {len(result.succeeded)} signature(s) removed, "
      f"{len(result.failed)} failed -> {output_path}")
```

#### Technical Details

No search runs first. The documentation recommends the by-type call for formats other than PDF,
where digital signatures are removed all at once rather than one by one. Note the enum spelling:
`SignatureType.DIGITAL`, upper case, where the C# API writes `SignatureType.Digital`.

**Key Components:**
- `SignatureType.DIGITAL`: the type to remove; for a PDF with several signers, use the list above
- no `DigitalSearchOptions`: the call needs no prior search

**Output:** `Approval: 1 signature(s) removed, 0 failed`, and the DOCX then reports
`0 digital signature(s)`.

## Best Practices

- Read before you delete. The signer's name is in the certificate, so a listing pass is the only
  way to write a correct filter.
- Copy, then open. `delete()` changes the open document; copying first is what keeps the signed
  original signed.
- Check `failed` as well as `succeeded`; a partial removal otherwise reads as a success.
- Verify by reading the written file. `main()` here asserts what each read returns - 1 left after
  the withdrawal, 0 after the clear, 0 in the DOCX.
- Treat removal as a change, not an erasure. In a PDF, `delete()` appends the change as an
  incremental update, so the earlier revision - signature included - stays inside the file and can
  be recovered from it.
- Pick the call by format. Per-signer withdrawal is the PDF route; for other formats the
  recommended call is the by-type delete. I would give the two different names in a service, so
  nobody expects a per-signer withdrawal on a DOCX.

## How do I remove just one party's signature?

Search with `DigitalSearchOptions.subject_name` set to text from that signer's certificate subject,
take the match, and pass it to `delete()`, which returns `True` when the signature came off. The
documentation supports this per-signer removal for PDF documents. For most other formats it
recommends `delete(SignatureType.DIGITAL)`, which removes the digital signatures together rather
than one at a time.

## Additional Resources

For more detail on reading, removing and re-checking digital signatures in Python, these resources
are the next stop:

* **How to Remove Digital Signatures from PDF and Word Documents in Python - 4 Tutorials** - the
  step-by-step guide to this repository, with the full method bodies:
  [Read the article](https://docs.groupdocs.com/signature/python-net/use-cases/remove-digital-signatures/)

* **How to Remove Digital Signatures in Python: One Signer, a Whole PDF, or a Word File** - the
  same build written as an article, starting from the withdrawal scenario:
  [Read the article](https://blog.groupdocs.com/signature/remove-digital-signatures-python-net/)

* **Delete Digital Signatures from Documents** - the delete API reference for Python:
  [Read the article](https://docs.groupdocs.com/signature/python-net/delete-digital-signatures-from-documents/)

* **Search for Digital e-Signatures** - the search these filters are built on, including the
  certificate fields it returns:
  [Read the article](https://docs.groupdocs.com/signature/python-net/search-for-digital-e-signatures/)

## Keywords

`remove digital signature python`, `delete signature python`, `groupdocs signature python`,
`digitalsearchoptions`, `subject_name`, `signaturetype.digital`, `deleteresult`,
`certificate subject`, `sign_time`, `is_valid`, `withdraw signature`, `reopen signed pdf`,
`unsign docx`, `signed word document`, `digital signature removal`, `pdf signature`,
`python via .net`, `self-signed certificate`, `document approval`, `contract revision`

## Support

For technical support, visit:
- [Free Support Forum](https://forum.groupdocs.com/c/signature/13)
- [Product Documentation](https://docs.groupdocs.com/signature/python-net/)
- [Get Temporary License](https://purchase.groupdocs.com/temp-license/100124)
