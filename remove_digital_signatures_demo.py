# Topic: Remove digital signatures from documents - list who signed a contract, withdraw one party's signature from a
# PDF and keep the other, reopen a fully signed PDF for changes, and remove the signature from a Word approval form.
# Uses GroupDocs.Signature for Python via .NET. All names, numbers and addresses in this sample are fictional; the
# certificates are self-signed demo certificates.

import os
import shutil
import sys

import groupdocs.signature as gs
from groupdocs.signature import Signature
from groupdocs.signature.domain import SignatureType
from groupdocs.signature.options import DigitalSearchOptions

DOCS = "documents"
RESULT = "Result"


def apply_license() -> None:
    # Point this at your .lic file to remove evaluation limits.
    # Get a free temporary licence: https://purchase.groupdocs.com/temporary-license
    license_path = "REPLACE_WITH_YOUR_LICENSE_PATH"
    if os.path.exists(license_path):
        gs.License().set_license(license_path)
        print("[license] applied")
    else:
        print("[license] no licence set - running in evaluation mode")


def list_digital_signatures(path: str) -> int:
    """
    Prints every digital signature in a document - signer, signing time and whether it is valid - and returns how
    many there are.

    Remarks:
        search() with DigitalSearchOptions returns DigitalSignature objects. certificate.subject names the signer,
        sign_time is the signing time stored in the document and is_valid is True when the signature still matches
        the document. Run it before a removal to see who signed, and after it to confirm what is left.
    """
    with Signature(path) as signature:
        found = signature.search([DigitalSearchOptions()]).signatures
        print(f"{os.path.basename(path)}: {len(found)} digital signature(s)")
        for digital in found:
            print(f"  {digital.certificate.subject}, signed {digital.sign_time:%Y-%m-%d %H:%M}, "
                  f"valid: {digital.is_valid}")
        return len(found)


def remove_signature_of_signer(source_path: str, output_path: str, subject_name: str) -> bool:
    """
    Removes the digital signature of one signer from a PDF and keeps the others - here the client's signature on a
    service agreement that the client has to sign again.

    Remarks:
        delete() saves the change into the document that was opened, so the agreement is copied to the output path
        first. subject_name on DigitalSearchOptions narrows the search to certificates whose subject contains the
        given text, case ignored. One found signature goes to delete(), which returns True when it was removed.
        Removing one signature out of several is supported for PDF documents.
    """
    shutil.copyfile(source_path, output_path)
    with Signature(output_path) as signature:
        options = DigitalSearchOptions()
        options.subject_name = subject_name
        found = signature.search([options]).signatures
        if not found:
            print(f"Agreement: no signature by {subject_name} found")
            return False

        signer_signature = found[0]
        subject = signer_signature.certificate.subject
        removed = signature.delete(signer_signature)
        print(f"Agreement: signature of {subject} removed: {removed} -> {output_path}")
        return removed


def remove_all_signatures_from_pdf(source_path: str, output_path: str) -> int:
    """
    Removes every digital signature from a PDF, so a fully signed agreement can be changed and sent for signing again.

    Remarks:
        search() collects the signatures of all signers, and the whole list goes to one delete() call. The returned
        DeleteResult lists the removed signatures in succeeded and the ones that could not be removed in failed.
        The visible signature boxes on the page go together with the signatures.
    """
    shutil.copyfile(source_path, output_path)
    with Signature(output_path) as signature:
        to_remove = signature.search([DigitalSearchOptions()]).signatures
        result = signature.delete(to_remove)
        print(f"Agreement: {len(result.succeeded)} signature(s) removed, {len(result.failed)} failed -> {output_path}")
        return len(result.succeeded)


def remove_all_signatures_from_word(source_path: str, output_path: str) -> int:
    """
    Removes the digital signature from a Word document - here a purchase approval that has to be revised and
    approved again.

    Remarks:
        delete(SignatureType.DIGITAL) removes the digital signatures with no search first. The docs recommend it
        for formats other than PDF, where signatures are removed all at once, not one by one. For a PDF with
        several signatures, search and delete the list, as remove_all_signatures_from_pdf does.
    """
    shutil.copyfile(source_path, output_path)
    with Signature(output_path) as signature:
        result = signature.delete(SignatureType.DIGITAL)
        print(f"Approval: {len(result.succeeded)} signature(s) removed, {len(result.failed)} failed -> {output_path}")
        return len(result.succeeded)


def main() -> int:
    os.makedirs(RESULT, exist_ok=True)
    apply_license()

    agreement = os.path.join(DOCS, "service-agreement-signed.pdf")
    approval = os.path.join(DOCS, "purchase-approval-signed.docx")

    for file in (agreement, approval):
        if not os.path.exists(file):
            print(f"Missing input: {os.path.abspath(file)}", file=sys.stderr)
            return 1

    withdrawn_client = os.path.join(RESULT, "service-agreement-client-signature-removed.pdf")
    reopened_agreement = os.path.join(RESULT, "service-agreement-all-signatures-removed.pdf")
    reopened_approval = os.path.join(RESULT, "purchase-approval-signature-removed.docx")

    signed_by = list_digital_signatures(agreement)
    print()

    client_removed = remove_signature_of_signer(agreement, withdrawn_client, "CN=Riley Hart")
    removed_from_pdf = remove_all_signatures_from_pdf(agreement, reopened_agreement)
    removed_from_word = remove_all_signatures_from_word(approval, reopened_approval)

    print()
    left_after_withdrawal = list_digital_signatures(withdrawn_client)
    left_on_agreement = list_digital_signatures(reopened_agreement)
    left_on_approval = list_digital_signatures(reopened_approval)

    ok = (signed_by == 2
          and client_removed and left_after_withdrawal == 1
          and removed_from_pdf == 2 and left_on_agreement == 0
          and removed_from_word == 1 and left_on_approval == 0)
    print()
    print("All digital signatures were removed as expected." if ok else "Unexpected result - check the lines above.")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
