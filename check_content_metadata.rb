#!/usr/bin/env ruby
# Informational content audit. Checks, per content file:
#   - Google Drive media IDs: malformed values and repeated primary thumbnails.
#   - Duplicate page addresses: two files in one collection that end up at the
#     same URL (the later one silently replaces the other on the live site).
#   - Missing photo descriptions: an article or activity image with no matching
#     image_alt field (screen-reader users then only hear the article title).
# Warnings are deliberately non-blocking: reused images and legacy metadata
# may be intentional, a failing audit would stop CMS editors from publishing
# anything, and this script cannot verify Drive sharing permissions (see
# check_drive_images.py for that). In GitHub Actions each warning is also
# printed as an annotation so it shows on the run page.
ROOT = File.expand_path(__dir__)
COLLECTIONS = %w[_posts _activities _profiles _photos _videos _kfi].freeze
ID_FIELDS = %w[image image_id drive_id profile-image profile_image thumbnail].freeze
ID_PATTERN = /\A[A-Za-z0-9_-]{10,}\z/
# Collections that build one page per file; the date prefix is not part of the URL.
PAGE_COLLECTIONS = %w[_posts _activities _profiles].freeze
# Image field => the field holding its description.
ALT_FIELDS = {
  'image' => 'image_alt', 'image_id' => 'image_alt', 'image2' => 'image2_alt',
  'image3' => 'image3_alt', 'image4' => 'image4_alt', 'image5' => 'image5_alt'
}.freeze

files = COLLECTIONS.flat_map { |dir| Dir.glob(File.join(ROOT, dir, '**', '*.md')) }
warnings = [] # each entry: [file or nil, message]
thumbnail_owners = Hash.new { |hash, key| hash[key] = [] }
slug_owners = Hash.new { |hash, key| hash[key] = [] }

files.each do |path|
  relative = path.delete_prefix("#{ROOT}/")
  collection = relative.split('/').first
  if PAGE_COLLECTIONS.include?(collection)
    slug = File.basename(path, '.md').sub(/\A\d{4}-\d{2}-\d{2}-/, '')
    slug_owners[[collection, slug]] << relative
  end

  source = File.read(path, encoding: 'UTF-8')
  front_matter = source.match(/\A---\s*\n(.*?)\n---\s*(?:\n|\z)/m)
  next unless front_matter

  fields = {}
  front_matter[1].each_line do |line|
    match = line.match(/^\s*([A-Za-z0-9_-]+)\s*:\s*(.*?)\s*$/)
    next unless match

    value = match[2].sub(/\s+#.*\z/, '').strip.sub(/\A['"]/, '').sub(/['"]\z/, '')
    value = '' if value == 'null' || value == '~'
    fields[match[1]] = value
  end

  fields.each do |field, value|
    next unless ID_FIELDS.include?(field) && !value.empty?

    unless ID_PATTERN.match?(value)
      warnings << [relative, "#{relative}: #{field} should be a Google Drive file ID, not a full URL or other text"]
      next
    end

    # Compare only primary thumbnails; gallery images may intentionally repeat.
    thumbnail_owners[value] << relative if %w[image image_id drive_id thumbnail].include?(field)
  end

  if %w[_posts _activities].include?(collection)
    ALT_FIELDS.each do |image_field, alt_field|
      next if fields.fetch(image_field, '').empty? || !fields.fetch(alt_field, '').empty?

      warnings << [relative, "#{relative}: #{image_field} has no #{alt_field} (screen readers will only hear the article title)"]
    end
  end
end

thumbnail_owners.each do |id, owners|
  next if owners.uniq.length < 2

  warnings << [nil, "Repeated thumbnail ID #{id}: #{owners.uniq.join(', ')}"]
end

slug_owners.each do |(collection, slug), owners|
  next if owners.length < 2

  warnings << [owners.last, "Duplicate page address /#{collection.delete_prefix('_')}/#{slug}: #{owners.join(' and ')} " \
                            'build to the same URL, so only one of them can be opened. Rename one file.']
end

puts "Content metadata audit: scanned #{files.length} content files."
if warnings.empty?
  puts 'No suspicious media IDs, repeated thumbnails, duplicate page addresses or missing photo descriptions found.'
else
  puts "Found #{warnings.length} warning(s); these are advisory and do not block deployment:"
  warnings.each { |_file, message| puts "  - #{message}" }
  if ENV['GITHUB_ACTIONS']
    warnings.each do |file, message|
      location = file ? "file=#{file}," : ''
      puts "::warning #{location}title=Content audit::#{message.gsub(/[\r\n%]/, ' ')}"
    end
  end
end
